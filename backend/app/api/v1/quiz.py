"""Quiz engine: adaptive placement test, lesson quizzes, SM-2 review queue, BKT attempt logging."""

from __future__ import annotations

from datetime import UTC
from typing import Any

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.bkt import bkt_update, sm2_schedule, suggest_mode_transition
from app.api.v1.lessons import maybe_issue_credential
from app.core.errors import AppError
from app.core.rbac import get_current_user
from app.db.base import utcnow
from app.db.session import get_db
from app.models.entities import MasteryState, Profile, Quiz, QuizAttempt, Skill, User
from app.schemas.all import PlacementSubmitIn, QuizAttemptIn

router = APIRouter(prefix="/quiz", tags=["quiz"])


@router.get("/placement")
async def get_placement_test(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    rows = (
        await db.execute(select(Quiz).where(Quiz.is_placement.is_(True)).order_by(Quiz.difficulty))
    ).scalars().all()
    skills = {s.id: s for s in (await db.execute(select(Skill))).scalars().all()}
    return {
        "items": [
            {
                "id": q.id,
                "skill_id": q.skill_id,
                "skill_slug": skills[q.skill_id].slug if q.skill_id in skills else "",
                "mode": q.mode,
                "difficulty": q.difficulty,
                "question_i18n": q.question_i18n,
                "options_i18n": q.options_i18n,
            }
            for q in rows
        ],
        "skippable": True,
    }


@router.post("/placement/submit")
async def submit_placement_test(
    payload: PlacementSubmitIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    by_mode: dict[str, list[bool]] = {"beginner": [], "intermediate": [], "pro": []}
    results: list[dict[str, Any]] = []

    for item in payload.answers:
        qid = item.get("quiz_id")
        sel = int(item.get("selected_index", -1))
        quiz = await db.get(Quiz, qid) if qid else None
        if not quiz:
            continue
        ok = sel == quiz.correct_index
        by_mode.setdefault(quiz.mode, []).append(ok)
        results.append({"quiz_id": quiz.id, "mode": quiz.mode, "correct": ok})

        ms = (
            await db.execute(
                select(MasteryState).where(
                    MasteryState.user_id == user.id, MasteryState.skill_id == quiz.skill_id
                )
            )
        ).scalar_one_or_none()
        if not ms:
            ms = MasteryState(
                user_id=user.id,
                skill_id=quiz.skill_id,
                p_known=0.2,
                attempts_count=0,
                correct_count=0,
                lessons_completed=0,
                lesson_ids_completed=[],
            )
            db.add(ms)
        ms.p_known = bkt_update(ms.p_known, ok)
        ms.attempts_count += 1
        if ok:
            ms.correct_count += 1

    beg_acc = sum(by_mode["beginner"]) / max(len(by_mode["beginner"]), 1)
    int_acc = sum(by_mode["intermediate"]) / max(len(by_mode["intermediate"]), 1)
    pro_acc = sum(by_mode["pro"]) / max(len(by_mode["pro"]), 1)

    if beg_acc >= 0.66 and int_acc >= 0.66 and pro_acc >= 0.66 and by_mode["pro"]:
        recommended = "pro"
    elif beg_acc >= 0.66 and int_acc >= 0.66 and by_mode["intermediate"]:
        recommended = "pro" if pro_acc >= 0.5 and by_mode["pro"] else "intermediate"
    elif beg_acc >= 0.66:
        recommended = "intermediate"
    else:
        recommended = "beginner"

    profile = (await db.execute(select(Profile).where(Profile.user_id == user.id))).scalar_one_or_none()
    if profile:
        profile.current_mode = recommended
    await db.commit()

    return {
        "recommended_mode": recommended,
        "accuracy_by_mode": {
            "beginner": round(beg_acc, 2),
            "intermediate": round(int_acc, 2),
            "pro": round(pro_acc, 2),
        },
        "total_answered": len(results),
        "results": results,
    }


@router.get("/lesson/{lesson_id}")
async def get_lesson_quizzes(lesson_id: str, db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    rows = (await db.execute(select(Quiz).where(Quiz.lesson_id == lesson_id))).scalars().all()
    return {
        "items": [
            {
                "id": q.id,
                "lesson_id": q.lesson_id,
                "skill_id": q.skill_id,
                "mode": q.mode,
                "difficulty": q.difficulty,
                "question_i18n": q.question_i18n,
                "options_i18n": q.options_i18n,
                "explanation_i18n": q.explanation_i18n,
            }
            for q in rows
        ]
    }


@router.get("/review-due")
async def get_review_due(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    now = utcnow()
    attempts = (
        await db.execute(
            select(QuizAttempt)
            .where(QuizAttempt.user_id == user.id, QuizAttempt.next_review_at.is_not(None))
            .order_by(QuizAttempt.next_review_at.asc())
        )
    ).scalars().all()

    seen_quizzes: set[str] = set()
    due_items: list[dict[str, Any]] = []
    for att in attempts:
        if not att.quiz_id or att.quiz_id in seen_quizzes:
            continue
        review_at = att.next_review_at
        if review_at and review_at.tzinfo is None:
            review_at = review_at.replace(tzinfo=UTC)
        if review_at and review_at <= now:
            quiz = await db.get(Quiz, att.quiz_id)
            if quiz:
                seen_quizzes.add(quiz.id)
                due_items.append({
                    "quiz_id": quiz.id,
                    "skill_id": quiz.skill_id,
                    "question_i18n": quiz.question_i18n,
                    "options_i18n": quiz.options_i18n,
                    "interval_days": att.interval_days,
                })
        if len(due_items) >= 10:
            break
    return {"items": due_items, "due_count": len(due_items)}


@router.post("/attempt")
async def submit_quiz_attempt(
    payload: QuizAttemptIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    existing = (
        await db.execute(select(QuizAttempt).where(QuizAttempt.client_id == payload.client_id))
    ).scalar_one_or_none()
    if existing:
        return {
            "status": "duplicate_ignored",
            "attempt_id": existing.id,
            "is_correct": existing.is_correct,
        }

    skill = await db.get(Skill, payload.skill_id)
    if not skill:
        raise AppError("SKILL_NOT_FOUND", "Skill not found", status.HTTP_404_NOT_FOUND)

    is_correct = False
    explanation: dict[str, str] = {}
    if payload.quiz_id:
        quiz = await db.get(Quiz, payload.quiz_id)
        if quiz:
            is_correct = payload.selected_index == quiz.correct_index
            explanation = quiz.explanation_i18n

    prev_att = (
        await db.execute(
            select(QuizAttempt)
            .where(QuizAttempt.user_id == user.id, QuizAttempt.quiz_id == payload.quiz_id)
            .order_by(QuizAttempt.attempted_at.desc())
        )
    ).scalars().first() if payload.quiz_id else None

    new_ef, new_interval, next_review = sm2_schedule(
        is_correct=is_correct,
        ease_factor=prev_att.ease_factor if prev_att else 2.5,
        interval_days=prev_att.interval_days if prev_att else 1,
    )

    attempt = QuizAttempt(
        user_id=user.id,
        quiz_id=payload.quiz_id,
        lesson_id=payload.lesson_id,
        skill_id=payload.skill_id,
        client_id=payload.client_id,
        selected_index=payload.selected_index,
        is_correct=is_correct,
        response_ms=payload.response_ms,
        mode_at_attempt=payload.mode_at_attempt,
        completed_task=payload.completed_task,
        ease_factor=new_ef,
        interval_days=new_interval,
        next_review_at=next_review,
    )
    db.add(attempt)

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
    ms.p_known = bkt_update(ms.p_known, is_correct)
    ms.attempts_count += 1
    if is_correct:
        ms.correct_count += 1

    all_ms = (
        await db.execute(select(MasteryState, Skill).join(Skill, Skill.id == MasteryState.skill_id).where(MasteryState.user_id == user.id))
    ).all()
    tuples = [(sk.mode, m.p_known, m.attempts_count) for m, sk in all_ms]
    profile = (await db.execute(select(Profile).where(Profile.user_id == user.id))).scalar_one_or_none()
    suggested = suggest_mode_transition(profile.current_mode if profile else "beginner", tuples)
    ms.suggested_mode = suggested

    cred = await maybe_issue_credential(db, user, skill, ms)
    await db.commit()

    return {
        "status": "recorded",
        "attempt_id": attempt.id,
        "is_correct": is_correct,
        "explanation_i18n": explanation,
        "p_known": ms.p_known,
        "suggested_mode": suggested,
        "next_review_at": next_review.isoformat(),
        "interval_days": new_interval,
        "credential_issued": cred.verification_code if cred else None,
    }
