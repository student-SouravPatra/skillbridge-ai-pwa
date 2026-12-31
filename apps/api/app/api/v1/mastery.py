"""Mastery states, BKT promotion/demotion suggestions, manual override & gentle streaks."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.bkt import suggest_mode_transition
from app.core.rbac import get_current_user
from app.db.session import get_db
from app.models.entities import MasteryState, Profile, Skill, User
from app.schemas.all import ModeOverrideIn

router = APIRouter(prefix="/mastery", tags=["mastery"])


@router.get("")
async def get_my_mastery(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    profile = (await db.execute(select(Profile).where(Profile.user_id == user.id))).scalar_one_or_none()
    current_mode = profile.current_mode if profile else "beginner"

    rows = (
        await db.execute(
            select(Skill, MasteryState)
            .outerjoin(
                MasteryState,
                (MasteryState.skill_id == Skill.id) & (MasteryState.user_id == user.id),
            )
            .order_by(Skill.order_index)
        )
    ).all()

    items = []
    tuples = []
    for sk, ms in rows:
        p_known = ms.p_known if ms else 0.2
        att = ms.attempts_count if ms else 0
        tuples.append((sk.mode, p_known, att))
        items.append({
            "skill_id": sk.id,
            "skill_slug": sk.slug,
            "mode": sk.mode,
            "title_i18n": sk.title_i18n,
            "p_known": round(p_known, 3),
            "attempts_count": att,
            "correct_count": ms.correct_count if ms else 0,
            "lessons_completed": ms.lessons_completed if ms else 0,
            "mastered": p_known >= 0.80 or (ms is not None and ms.lessons_completed >= 5),
        })

    suggested = suggest_mode_transition(current_mode, tuples)
    return {
        "current_mode": current_mode,
        "suggested_mode": suggested,
        "algorithm": "Bayesian Knowledge Tracing (BKT v1; DKT upgrade path documented)",
        "skills": items,
    }


@router.post("/mode")
async def override_mode(
    payload: ModeOverrideIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    profile = (await db.execute(select(Profile).where(Profile.user_id == user.id))).scalar_one_or_none()
    if profile:
        profile.current_mode = payload.mode
        await db.commit()
    return {"status": "updated", "current_mode": payload.mode}


@router.get("/streak")
async def get_streak_and_badges(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    profile = (await db.execute(select(Profile).where(Profile.user_id == user.id))).scalar_one_or_none()
    mastery_rows = (
        await db.execute(select(MasteryState).where(MasteryState.user_id == user.id))
    ).scalars().all()

    total_lessons = sum(m.lessons_completed for m in mastery_rows)
    total_attempts = sum(m.attempts_count for m in mastery_rows)
    badges = []
    if total_lessons >= 1:
        badges.append({"id": "first_step", "label": "First Lesson", "icon": "sprout"})
    if total_lessons >= 5:
        badges.append({"id": "steady_learner", "label": "5 Lessons Complete", "icon": "award"})
    if total_attempts >= 3:
        badges.append({"id": "quiz_builder", "label": "Quiz Explorer", "icon": "check"})
    if profile and profile.streak_days >= 3:
        badges.append({"id": "grace_streak", "label": "3-Day Calm Streak", "icon": "flame"})

    return {
        "streak_days": profile.streak_days if profile else 0,
        "grace_days_remaining": profile.grace_days_remaining if profile else 2,
        "weekly_goal_minutes": profile.weekly_goal_minutes if profile else 60,
        "estimated_minutes_done": total_lessons * 6,
        "badges": badges,
    }
