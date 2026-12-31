"""Lessons, skills graph, downloadable offline packs, and lesson completion endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.bkt import bkt_update
from app.core.errors import AppError
from app.core.rbac import get_current_user, get_optional_user
from app.db.base import utcnow
from app.db.session import get_db
from app.models.entities import (
    Credential,
    Language,
    Lesson,
    LessonPack,
    MasteryState,
    Passport,
    Profile,
    Quiz,
    Skill,
    SkillGraph,
    User,
)
from app.services.passport import (
    build_credential_payload,
    generate_verification_code,
    sign_credential_payload,
)

router = APIRouter(prefix="/lessons", tags=["lessons"])


@router.get("/languages")
async def list_languages(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    rows = (
        await db.execute(
            select(Language).where(Language.enabled.is_(True)).order_by(Language.display_order)
        )
    ).scalars().all()
    return {
        "items": [
            {
                "code": r.code,
                "name_en": r.name_en,
                "native_name": r.native_name,
                "script": r.script,
                "rtl": r.rtl,
                "tts_voice": r.tts_voice,
            }
            for r in rows
        ]
    }


@router.get("/skills")
async def list_skills(
    mode: str | None = Query(default=None),
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    stmt = select(Skill).order_by(Skill.order_index)
    if mode:
        stmt = stmt.where(Skill.mode == mode)
    skills = (await db.execute(stmt)).scalars().all()

    prereqs_rows = (await db.execute(select(SkillGraph))).scalars().all()
    prereq_map: dict[str, list[str]] = {}
    for row in prereqs_rows:
        prereq_map.setdefault(row.skill_id, []).append(row.prerequisite_skill_id)

    mastery_map: dict[str, MasteryState] = {}
    if user:
        mrows = (await db.execute(select(MasteryState).where(MasteryState.user_id == user.id))).scalars().all()
        mastery_map = {m.skill_id: m for m in mrows}

    items = []
    for sk in skills:
        ms = mastery_map.get(sk.id)
        items.append({
            "id": sk.id,
            "slug": sk.slug,
            "mode": sk.mode,
            "domain": sk.domain,
            "title_i18n": sk.title_i18n,
            "description_i18n": sk.description_i18n,
            "icon": sk.icon,
            "estimated_hours": sk.estimated_hours,
            "prerequisite_skill_ids": prereq_map.get(sk.id, []),
            "mastery": {
                "p_known": ms.p_known if ms else 0.2,
                "lessons_completed": ms.lessons_completed if ms else 0,
            } if user else None,
        })
    return {"items": items, "total": len(items)}


@router.get("/packs")
async def list_packs(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    packs = (await db.execute(select(LessonPack))).scalars().all()
    skills = {s.id: s for s in (await db.execute(select(Skill))).scalars().all()}
    return {
        "items": [
            {
                "id": p.id,
                "slug": p.slug,
                "skill_id": p.skill_id,
                "skill_slug": skills[p.skill_id].slug if p.skill_id in skills else "",
                "mode": skills[p.skill_id].mode if p.skill_id in skills else "beginner",
                "title_i18n": p.title_i18n,
                "version": p.version,
                "size_bytes": p.size_bytes,
                "lesson_count": p.lesson_count,
                "audio_format": p.audio_format,
            }
            for p in packs
        ]
    }


@router.get("/packs/{slug}/download")
async def download_pack(slug: str, db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Return full offline JSON bundle (lessons + quizzes) for IndexedDB storage."""
    pack = (await db.execute(select(LessonPack).where(LessonPack.slug == slug))).scalar_one_or_none()
    if not pack:
        raise AppError("PACK_NOT_FOUND", "Lesson pack not found", status.HTTP_404_NOT_FOUND)
    skill = await db.get(Skill, pack.skill_id)
    lessons = (
        await db.execute(
            select(Lesson)
            .where(Lesson.pack_id == pack.id, Lesson.status == "published")
            .order_by(Lesson.order_index)
        )
    ).scalars().all()
    lesson_ids = [lesson.id for lesson in lessons]
    quizzes = (
        await db.execute(select(Quiz).where(Quiz.lesson_id.in_(lesson_ids)))
    ).scalars().all() if lesson_ids else []

    return {
        "pack": {
            "id": pack.id,
            "slug": pack.slug,
            "skill_id": pack.skill_id,
            "skill_slug": skill.slug if skill else "",
            "mode": skill.mode if skill else "beginner",
            "title_i18n": pack.title_i18n,
            "version": pack.version,
            "size_bytes": pack.size_bytes,
            "audio_format": pack.audio_format,
            "downloaded_at": utcnow().isoformat(),
        },
        "lessons": [
            {
                "id": lesson.id,
                "slug": lesson.slug,
                "skill_id": lesson.skill_id,
                "mode": lesson.mode,
                "order_index": lesson.order_index,
                "duration_minutes": lesson.duration_minutes,
                "content_i18n": lesson.content_i18n,
                "audio_urls": lesson.audio_urls,
            }
            for lesson in lessons
        ],
        "quizzes": [
            {
                "id": q.id,
                "lesson_id": q.lesson_id,
                "skill_id": q.skill_id,
                "question_i18n": q.question_i18n,
                "options_i18n": q.options_i18n,
                "correct_index": q.correct_index,
                "explanation_i18n": q.explanation_i18n,
            }
            for q in quizzes
        ],
    }


@router.get("")
async def list_lessons(
    mode: str | None = None,
    skill_slug: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    stmt = select(Lesson).where(Lesson.status == "published").order_by(Lesson.order_index)
    if mode:
        stmt = stmt.where(Lesson.mode == mode)
    if skill_slug:
        skill = (await db.execute(select(Skill).where(Skill.slug == skill_slug))).scalar_one_or_none()
        if skill:
            stmt = stmt.where(Lesson.skill_id == skill.id)
    all_rows = (await db.execute(stmt)).scalars().all()
    total = len(all_rows)
    start = (page - 1) * page_size
    page_rows = all_rows[start : start + page_size]

    skills = {s.id: s for s in (await db.execute(select(Skill))).scalars().all()}
    return {
        "items": [
            {
                "id": lesson.id,
                "slug": lesson.slug,
                "skill_id": lesson.skill_id,
                "skill_slug": skills[lesson.skill_id].slug if lesson.skill_id in skills else "",
                "mode": lesson.mode,
                "order_index": lesson.order_index,
                "duration_minutes": lesson.duration_minutes,
                "title_en": (lesson.content_i18n.get("en") or {}).get("title", lesson.slug),
                "title_hi": (lesson.content_i18n.get("hi") or {}).get("title", lesson.slug),
                "summary_en": (lesson.content_i18n.get("en") or {}).get("summary", ""),
                "audio_urls": lesson.audio_urls,
            }
            for lesson in page_rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    }


@router.get("/{slug}")
async def get_lesson_detail(slug: str, db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    lesson = (
        await db.execute(select(Lesson).where(Lesson.slug == slug, Lesson.status == "published"))
    ).scalar_one_or_none()
    if not lesson:
        raise AppError("LESSON_NOT_FOUND", "Lesson not found", status.HTTP_404_NOT_FOUND)
    skill = await db.get(Skill, lesson.skill_id)
    quizzes = (await db.execute(select(Quiz).where(Quiz.lesson_id == lesson.id))).scalars().all()
    return {
        "id": lesson.id,
        "slug": lesson.slug,
        "skill_id": lesson.skill_id,
        "skill_slug": skill.slug if skill else "",
        "skill_title_i18n": skill.title_i18n if skill else {},
        "mode": lesson.mode,
        "order_index": lesson.order_index,
        "duration_minutes": lesson.duration_minutes,
        "content_i18n": lesson.content_i18n,
        "audio_urls": lesson.audio_urls,
        "quizzes": [
            {
                "id": q.id,
                "question_i18n": q.question_i18n,
                "options_i18n": q.options_i18n,
                "explanation_i18n": q.explanation_i18n,
                "difficulty": q.difficulty,
            }
            for q in quizzes
        ],
    }


async def maybe_issue_credential(db: AsyncSession, user: User, skill: Skill, mastery: MasteryState) -> Credential | None:
    """Automatically issue a tamper-evident Skill Passport credential once mastered (>= 0.80 or 5 lessons)."""
    if mastery.p_known < 0.80 and mastery.lessons_completed < 5:
        return None
    existing = (
        await db.execute(
            select(Credential).where(Credential.user_id == user.id, Credential.skill_id == skill.id)
        )
    ).scalar_one_or_none()
    if existing:
        return existing

    passport = (await db.execute(select(Passport).where(Passport.user_id == user.id))).scalar_one_or_none()
    if not passport:
        passport = Passport(user_id=user.id, public_slug=f"u-{user.id[:8]}")
        db.add(passport)
        await db.flush()

    code = generate_verification_code()
    issued = utcnow()
    payload = build_credential_payload(
        verification_code=code,
        user_id=user.id,
        skill_slug=skill.slug,
        level=skill.mode,
        mastery_score=mastery.p_known,
        issued_at=issued,
    )
    phash, sig, kid = sign_credential_payload(payload)
    cred = Credential(
        passport_id=passport.id,
        user_id=user.id,
        skill_id=skill.id,
        verification_code=code,
        title_i18n=skill.title_i18n,
        level=skill.mode,
        mastery_score=mastery.p_known,
        issued_at=issued,
        payload_hash=phash,
        signature=sig,
        key_id=kid,
        qr_payload=f"/en/verify/{code}",
    )
    db.add(cred)
    await db.flush()
    return cred


@router.post("/{lesson_id}/complete")
async def complete_lesson(
    lesson_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    lesson = await db.get(Lesson, lesson_id)
    if not lesson:
        raise AppError("LESSON_NOT_FOUND", "Lesson not found", status.HTTP_404_NOT_FOUND)
    skill = await db.get(Skill, lesson.skill_id)
    if not skill:
        raise AppError("SKILL_NOT_FOUND", "Skill not found", status.HTTP_404_NOT_FOUND)

    ms = (
        await db.execute(
            select(MasteryState).where(
                MasteryState.user_id == user.id, MasteryState.skill_id == skill.id
            )
        )
    ).scalar_one_or_none()
    if not ms:
        ms = MasteryState(
            user_id=user.id,
            skill_id=skill.id,
            p_known=0.2,
            attempts_count=0,
            correct_count=0,
            lessons_completed=0,
            lesson_ids_completed=[],
        )
        db.add(ms)

    done_ids = list(ms.lesson_ids_completed or [])
    if lesson.id not in done_ids:
        done_ids.append(lesson.id)
        ms.lesson_ids_completed = done_ids
        ms.lessons_completed = len(done_ids)
        ms.p_known = bkt_update(ms.p_known, True)

    # Update gentle streak with grace day support
    profile = (await db.execute(select(Profile).where(Profile.user_id == user.id))).scalar_one_or_none()
    if profile:
        today_str = utcnow().date().isoformat()
        if profile.last_active_date != today_str:
            profile.streak_days += 1
            profile.last_active_date = today_str

    cred = await maybe_issue_credential(db, user, skill, ms)
    await db.commit()
    return {
        "status": "completed",
        "skill_slug": skill.slug,
        "lessons_completed": ms.lessons_completed,
        "p_known": ms.p_known,
        "credential_issued": cred.verification_code if cred else None,
    }
