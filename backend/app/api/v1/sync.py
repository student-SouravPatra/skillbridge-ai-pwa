"""Offline sync endpoints: idempotent attempt replay + LWW per-field profile merge."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.bkt import bkt_update, sm2_schedule
from app.api.v1.lessons import maybe_issue_credential
from app.core.rbac import get_current_user
from app.db.base import utcnow
from app.db.session import get_db
from app.models.entities import Lesson, MasteryState, Profile, Quiz, QuizAttempt, Skill, User
from app.schemas.all import SyncPushIn
from app.services.sync import merge_profile_fields

router = APIRouter(prefix="/sync", tags=["sync"])


@router.post("/push")
async def sync_push(
    payload: SyncPushIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    applied_attempts = 0
    duplicate_attempts = 0
    issued_creds: list[str] = []

    for att in payload.attempts:
        existing = (
            await db.execute(select(QuizAttempt).where(QuizAttempt.client_id == att.client_id))
        ).scalar_one_or_none()
        if existing:
            duplicate_attempts += 1
            continue
        skill = await db.get(Skill, att.skill_id)
        if not skill:
            continue
        quiz = await db.get(Quiz, att.quiz_id) if att.quiz_id else None
        is_correct = quiz is not None and att.selected_index == quiz.correct_index
        new_ef, new_interval, next_rev = sm2_schedule(is_correct)
        db.add(
            QuizAttempt(
                user_id=user.id,
                quiz_id=att.quiz_id,
                lesson_id=att.lesson_id,
                skill_id=att.skill_id,
                client_id=att.client_id,
                selected_index=att.selected_index,
                is_correct=is_correct,
                response_ms=att.response_ms,
                mode_at_attempt=att.mode_at_attempt,
                completed_task=att.completed_task,
                ease_factor=new_ef,
                interval_days=new_interval,
                next_review_at=next_rev,
                synced_at=utcnow(),
            )
        )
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
        cred = await maybe_issue_credential(db, user, skill, ms)
        if cred and cred.verification_code not in issued_creds:
            issued_creds.append(cred.verification_code)
        applied_attempts += 1

    # Completed lesson IDs union merge
    lessons_added = 0
    for lid in payload.completed_lesson_ids:
        lesson = await db.get(Lesson, lid)
        if not lesson:
            continue
        skill = await db.get(Skill, lesson.skill_id)
        if not skill:
            continue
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
        done = list(ms.lesson_ids_completed or [])
        if lid not in done:
            done.append(lid)
            ms.lesson_ids_completed = done
            ms.lessons_completed = len(done)
            ms.p_known = bkt_update(ms.p_known, True)
            lessons_added += 1
        cred = await maybe_issue_credential(db, user, skill, ms)
        if cred and cred.verification_code not in issued_creds:
            issued_creds.append(cred.verification_code)

    # Profile LWW per-field merge
    profile = (await db.execute(select(Profile).where(Profile.user_id == user.id))).scalar_one_or_none()
    applied_fields: dict[str, Any] = {}
    conflict_fields: list[str] = []
    if profile and payload.profile_fields:
        current_vals = {
            k: getattr(profile, k)
            for k in payload.profile_fields
            if hasattr(profile, k)
        }
        applied_fields, new_vmap, conflict_fields = merge_profile_fields(
            current_vals, profile.version_map or {}, payload.profile_fields
        )
        for field, value in applied_fields.items():
            setattr(profile, field, value)
        profile.version_map = new_vmap

    await db.commit()
    return {
        "status": "synced",
        "server_time": utcnow().isoformat(),
        "applied_attempts": applied_attempts,
        "duplicate_attempts": duplicate_attempts,
        "lessons_added": lessons_added,
        "applied_profile_fields": list(applied_fields.keys()),
        "conflict_fields_kept_server": conflict_fields,
        "credentials_issued": issued_creds,
    }


@router.get("/pull")
async def sync_pull(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    profile = (await db.execute(select(Profile).where(Profile.user_id == user.id))).scalar_one_or_none()
    masteries = (await db.execute(select(MasteryState).where(MasteryState.user_id == user.id))).scalars().all()
    return {
        "server_time": utcnow().isoformat(),
        "profile_version_map": profile.version_map if profile else {},
        "mastery": [
            {
                "skill_id": m.skill_id,
                "p_known": m.p_known,
                "lessons_completed": m.lessons_completed,
                "lesson_ids_completed": m.lesson_ids_completed,
            }
            for m in masteries
        ],
    }
