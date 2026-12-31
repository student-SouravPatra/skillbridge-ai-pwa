"""Skill Passport endpoints: owner view, sharing toggle, public tamper-evident verification & appeal."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.core.rbac import get_current_user
from app.db.session import get_db
from app.models.entities import Credential, Passport, Profile, Skill, User
from app.schemas.all import CredentialAppealIn, PassportShareIn
from app.services.passport import verify_credential_signature

router = APIRouter(prefix="/passport", tags=["passport"])


@router.get("/me")
async def get_my_passport(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    passport = (await db.execute(select(Passport).where(Passport.user_id == user.id))).scalar_one_or_none()
    if not passport:
        passport = Passport(user_id=user.id, public_slug=f"u-{user.id[:8]}")
        db.add(passport)
        await db.commit()

    creds = (
        await db.execute(
            select(Credential).where(Credential.user_id == user.id).order_by(Credential.issued_at.desc())
        )
    ).scalars().all()
    skills = {s.id: s for s in (await db.execute(select(Skill))).scalars().all()}
    profile = (await db.execute(select(Profile).where(Profile.user_id == user.id))).scalar_one_or_none()

    return {
        "passport_id": passport.id,
        "public_slug": passport.public_slug,
        "share_enabled": passport.share_enabled,
        "holder_name": profile.display_name if profile else "Learner",
        "city": profile.city if profile else "",
        "state": profile.state if profile else "",
        "credentials": [
            {
                "id": c.id,
                "skill_id": c.skill_id,
                "skill_slug": skills[c.skill_id].slug if c.skill_id in skills else "",
                "verification_code": c.verification_code,
                "title_i18n": c.title_i18n,
                "level": c.level,
                "mastery_score": c.mastery_score,
                "issued_at": c.issued_at.isoformat(),
                "payload_hash": c.payload_hash,
                "key_id": c.key_id,
                "qr_payload": c.qr_payload,
                "revoked": c.revoked_at is not None,
                "appeal_status": c.appeal_status,
                "signature_valid": verify_credential_signature(c.payload_hash, c.signature),
            }
            for c in creds
        ],
    }


@router.patch("/me/share")
async def update_passport_sharing(
    payload: PassportShareIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    passport = (await db.execute(select(Passport).where(Passport.user_id == user.id))).scalar_one_or_none()
    if not passport:
        raise AppError("NOT_FOUND", "Passport not found", status.HTTP_404_NOT_FOUND)
    passport.share_enabled = payload.share_enabled
    await db.commit()
    return {"status": "updated", "share_enabled": passport.share_enabled}


@router.get("/verify/{code}")
async def verify_credential_public(code: str, db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    cred = (
        await db.execute(select(Credential).where(Credential.verification_code == code.strip()))
    ).scalar_one_or_none()
    if not cred:
        return {
            "valid": False,
            "reason": "Credential code not found.",
            "verification_code": code,
        }
    passport = await db.get(Passport, cred.passport_id)
    if passport and not passport.share_enabled:
        return {
            "valid": False,
            "reason": "Holder has paused public sharing for this Skill Passport.",
            "verification_code": code,
        }
    if cred.revoked_at is not None:
        return {
            "valid": False,
            "reason": "Credential has been revoked by issuer.",
            "verification_code": code,
        }

    sig_ok = verify_credential_signature(cred.payload_hash, cred.signature)
    profile = (await db.execute(select(Profile).where(Profile.user_id == cred.user_id))).scalar_one_or_none()
    skill = await db.get(Skill, cred.skill_id)
    return {
        "valid": sig_ok,
        "verification_code": cred.verification_code,
        "holder_name": profile.display_name if profile else "SkillBridge Learner",
        "title_i18n": cred.title_i18n,
        "skill_slug": skill.slug if skill else "",
        "level": cred.level,
        "mastery_score": cred.mastery_score,
        "issued_at": cred.issued_at.isoformat(),
        "payload_hash": cred.payload_hash,
        "key_id": cred.key_id,
        "tamper_check": "PASS — HMAC-SHA256 verified" if sig_ok else "FAIL — Signature mismatch",
        "appeal_status": cred.appeal_status,
    }


@router.post("/credentials/{credential_id}/appeal")
async def appeal_credential(
    credential_id: str,
    payload: CredentialAppealIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    cred = await db.get(Credential, credential_id)
    if not cred or cred.user_id != user.id:
        raise AppError("NOT_FOUND", "Credential not found", status.HTTP_404_NOT_FOUND)
    cred.appeal_status = "pending"
    cred.appeal_note = payload.note
    await db.commit()
    return {"status": "appeal_submitted", "credential_id": cred.id}
