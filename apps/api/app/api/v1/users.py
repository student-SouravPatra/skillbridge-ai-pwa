"""User profile, onboarding, DPDP Act consent ledger, data export & erasure endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit import write_audit_log
from app.core.rbac import get_current_user
from app.db.base import utcnow
from app.db.session import get_db
from app.models.entities import (
    Application,
    ConsentRecord,
    Credential,
    MasteryState,
    Profile,
    QuizAttempt,
    User,
)
from app.schemas.all import ConsentIn, OnboardingIn, ProfilePatchIn

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me")
async def get_me(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    pres = await db.execute(select(Profile).where(Profile.user_id == user.id))
    p = pres.scalar_one_or_none()
    return {
        "id": user.id,
        "email": user.email,
        "phone_e164": user.phone_e164,
        "role": user.role,
        "is_minor": user.is_minor,
        "guardian_consent_verified": user.guardian_consent_verified,
        "profile": {
            "display_name": p.display_name if p else "Learner",
            "preferred_language": p.preferred_language if p else "en",
            "current_mode": p.current_mode if p else "beginner",
            "goal": p.goal if p else "get_job",
            "trade": p.trade if p else "general",
            "city": p.city if p else "",
            "state": p.state if p else "",
            "pincode": p.pincode if p else "",
            "low_data_mode": p.low_data_mode if p else False,
            "font_scale": p.font_scale if p else 1.0,
            "dyslexia_font": p.dyslexia_font if p else False,
            "high_contrast": p.high_contrast if p else False,
            "store_voice_opt_in": p.store_voice_opt_in if p else False,
            "weekly_goal_minutes": p.weekly_goal_minutes if p else 60,
            "streak_days": p.streak_days if p else 0,
            "grace_days_remaining": p.grace_days_remaining if p else 2,
            "quiet_hours_start": p.quiet_hours_start if p else 21,
            "quiet_hours_end": p.quiet_hours_end if p else 8,
            "onboarding_completed": p.onboarding_completed if p else False,
            "resume_json": p.resume_json if p else {},
        },
    }


@router.patch("/me/profile")
async def update_profile(
    payload: ProfilePatchIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    pres = await db.execute(select(Profile).where(Profile.user_id == user.id))
    profile = pres.scalar_one_or_none()
    if not profile:
        profile = Profile(user_id=user.id)
        db.add(profile)
        await db.flush()

    now_iso = utcnow().isoformat()
    vmap = dict(profile.version_map or {})
    updates = payload.model_dump(exclude_none=True)
    for field, value in updates.items():
        setattr(profile, field, value)
        vmap[field] = {"value": value, "ts": now_iso}
    profile.version_map = vmap
    await db.commit()
    return {"status": "updated", "updated_fields": list(updates.keys())}


@router.post("/me/onboarding")
async def complete_onboarding(
    payload: OnboardingIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    pres = await db.execute(select(Profile).where(Profile.user_id == user.id))
    profile = pres.scalar_one_or_none()
    if not profile:
        profile = Profile(user_id=user.id)
        db.add(profile)
    profile.preferred_language = payload.preferred_language
    profile.display_name = payload.display_name
    profile.goal = payload.goal
    profile.trade = payload.trade
    profile.city = payload.city
    profile.state = payload.state
    profile.current_mode = payload.current_mode
    profile.store_voice_opt_in = payload.voice_storage_opt_in
    profile.onboarding_completed = True
    user.is_minor = payload.is_minor
    user.guardian_consent_verified = payload.guardian_consent_verified

    db.add(ConsentRecord(user_id=user.id, consent_type="privacy", granted=payload.privacy_consent))
    db.add(ConsentRecord(user_id=user.id, consent_type="voice_storage", granted=payload.voice_storage_opt_in))
    if payload.is_minor:
        db.add(
            ConsentRecord(
                user_id=user.id,
                consent_type="guardian",
                granted=payload.guardian_consent_verified,
            )
        )
    await db.commit()
    return {"status": "onboarded", "current_mode": profile.current_mode}


@router.get("/me/consents")
async def list_consents(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (
        await db.execute(
            select(ConsentRecord)
            .where(ConsentRecord.user_id == user.id)
            .order_by(ConsentRecord.recorded_at.desc())
        )
    ).scalars().all()
    return {
        "items": [
            {
                "id": r.id,
                "consent_type": r.consent_type,
                "granted": r.granted,
                "policy_version": r.policy_version,
                "recorded_at": r.recorded_at.isoformat(),
                "revoked_at": r.revoked_at.isoformat() if r.revoked_at else None,
            }
            for r in rows
        ]
    }


@router.post("/me/consents")
async def record_consent(
    payload: ConsentIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    rec = ConsentRecord(
        user_id=user.id,
        consent_type=payload.consent_type,
        granted=payload.granted,
        policy_version=payload.policy_version,
        revoked_at=None if payload.granted else utcnow(),
    )
    db.add(rec)
    if payload.consent_type == "voice_storage":
        pres = await db.execute(select(Profile).where(Profile.user_id == user.id))
        profile = pres.scalar_one_or_none()
        if profile:
            profile.store_voice_opt_in = payload.granted
    await db.commit()
    return {"status": "recorded", "consent_type": payload.consent_type}


@router.get("/me/export")
async def dpdp_export_data(
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """DPDP Act (India): export all personal & learning data in portable JSON."""
    profile = (await db.execute(select(Profile).where(Profile.user_id == user.id))).scalar_one_or_none()
    consents = (await db.execute(select(ConsentRecord).where(ConsentRecord.user_id == user.id))).scalars().all()
    mastery = (await db.execute(select(MasteryState).where(MasteryState.user_id == user.id))).scalars().all()
    attempts = (await db.execute(select(QuizAttempt).where(QuizAttempt.user_id == user.id))).scalars().all()
    creds = (await db.execute(select(Credential).where(Credential.user_id == user.id))).scalars().all()
    apps = (await db.execute(select(Application).where(Application.user_id == user.id))).scalars().all()

    await write_audit_log(
        db, action="user.dpdp_export", resource_type="user", resource_id=user.id,
        actor_id=user.id, ip=request.client.host if request.client else None,
    )
    await db.commit()

    return {
        "exported_at": utcnow().isoformat(),
        "policy": "DPDP Act 2023 (India) — Right to Access",
        "account": {"id": user.id, "email": user.email, "phone_e164": user.phone_e164, "role": user.role},
        "profile": {
            "display_name": profile.display_name if profile else None,
            "preferred_language": profile.preferred_language if profile else None,
            "current_mode": profile.current_mode if profile else None,
            "city": profile.city if profile else None,
            "state": profile.state if profile else None,
            "trade": profile.trade if profile else None,
            "resume_json": profile.resume_json if profile else {},
        },
        "consents": [
            {"consent_type": c.consent_type, "granted": c.granted, "recorded_at": c.recorded_at.isoformat()}
            for c in consents
        ],
        "mastery": [
            {"skill_id": m.skill_id, "p_known": m.p_known, "lessons_completed": m.lessons_completed}
            for m in mastery
        ],
        "attempts_count": len(attempts),
        "credentials": [
            {"code": c.verification_code, "level": c.level, "issued_at": c.issued_at.isoformat()}
            for c in creds
        ],
        "applications": [
            {"job_id": a.job_id, "status": a.status, "match_score": a.match_score}
            for a in apps
        ],
    }


@router.delete("/me")
async def dpdp_delete_my_data(
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """DPDP Act (India): permanent erasure of user account and personal records."""
    uid = user.id
    await write_audit_log(
        db,
        action="user.dpdp_erasure",
        resource_type="user",
        resource_id="anonymized",
        actor_id=None,
        metadata={"note": "User exercised right to erasure"},
        ip=request.client.host if request.client else None,
    )
    await db.delete(user)
    await db.commit()
    return {"status": "deleted", "erased_user_ref": uid[:8]}
