"""Authentication routes: phone OTP (mock dev), email register/login, JWT refresh rotation, logout."""

from __future__ import annotations

from fastapi import APIRouter, Cookie, Depends, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit import write_audit_log
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.rate_limit import rate_limit_dep
from app.core.rbac import get_current_user
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.db.base import utcnow
from app.db.session import get_db
from app.models.entities import ConsentRecord, Passport, Profile, User
from app.schemas.all import LoginIn, OtpRequestIn, OtpVerifyIn, RefreshIn, RegisterIn, TokenOut
from app.services.otp import request_otp, verify_otp

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    settings = get_settings()
    secure = settings.app_env == "production"
    response.set_cookie(
        "sb_access_token",
        access_token,
        httponly=True,
        samesite="lax",
        secure=secure,
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
    )
    response.set_cookie(
        "sb_refresh_token",
        refresh_token,
        httponly=True,
        samesite="lax",
        secure=secure,
        max_age=settings.refresh_token_expire_days * 86400,
        path="/",
    )


async def _issue_tokens(db: AsyncSession, response: Response, user: User) -> TokenOut:
    access = create_access_token(user.id, user.role)
    refresh, jti = create_refresh_token(user.id, user.role)
    user.refresh_token_jti = jti
    user.last_login_at = utcnow()
    await db.commit()

    pres = await db.execute(select(Profile).where(Profile.user_id == user.id))
    profile = pres.scalar_one_or_none()
    _set_auth_cookies(response, access, refresh)
    return TokenOut(
        access_token=access,
        refresh_token=refresh,
        user_id=user.id,
        role=user.role,
        display_name=profile.display_name if profile else "Learner",
        preferred_language=profile.preferred_language if profile else "en",
        current_mode=profile.current_mode if profile else "beginner",
        onboarding_completed=profile.onboarding_completed if profile else False,
    )


@router.post("/otp/request", dependencies=[Depends(rate_limit_dep("auth_otp", 20))])
async def otp_request(payload: OtpRequestIn, request: Request) -> dict[str, str]:
    phone = payload.phone_e164 if payload.phone_e164.startswith("+") else f"+{payload.phone_e164}"
    result = request_otp(phone)
    return result


@router.post("/otp/verify", response_model=TokenOut, dependencies=[Depends(rate_limit_dep("auth_otp", 20))])
async def otp_verify(
    payload: OtpVerifyIn,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenOut:
    phone = payload.phone_e164 if payload.phone_e164.startswith("+") else f"+{payload.phone_e164}"
    if not verify_otp(phone, payload.code):
        raise AppError("INVALID_OTP", "OTP code is invalid or expired", status.HTTP_401_UNAUTHORIZED)

    res = await db.execute(select(User).where(User.phone_e164 == phone))
    user = res.scalar_one_or_none()
    if not user:
        if payload.is_minor and not payload.guardian_consent_verified:
            raise AppError(
                "GUARDIAN_CONSENT_REQUIRED",
                "Under-18 learners require verified parent/guardian consent under DPDP Act.",
                status.HTTP_400_BAD_REQUEST,
            )
        user = User(
            phone_e164=phone,
            role="learner",
            is_minor=payload.is_minor,
            guardian_consent_verified=payload.guardian_consent_verified,
        )
        db.add(user)
        await db.flush()
        db.add(Profile(user_id=user.id, display_name="Learner", preferred_language=payload.preferred_language))
        db.add(Passport(user_id=user.id, public_slug=f"learner-{user.id[:8]}"))
        db.add(ConsentRecord(user_id=user.id, consent_type="privacy", granted=True))
        await write_audit_log(
            db, action="user.register_otp", resource_type="user", resource_id=user.id,
            actor_id=user.id, ip=request.client.host if request.client else None,
        )

    return await _issue_tokens(db, response, user)


@router.post("/register", response_model=TokenOut, status_code=201, dependencies=[Depends(rate_limit_dep("auth", 20))])
async def register(
    payload: RegisterIn,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenOut:
    existing = await db.execute(select(User).where(User.email == payload.email.lower()))
    if existing.scalar_one_or_none():
        raise AppError("EMAIL_EXISTS", "An account with this email already exists", status.HTTP_409_CONFLICT)

    if payload.is_minor and not payload.guardian_consent_verified:
        raise AppError(
            "GUARDIAN_CONSENT_REQUIRED",
            "Under-18 learners require parent/guardian consent verification under DPDP Act.",
            status.HTTP_400_BAD_REQUEST,
        )

    user = User(
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        role=payload.role,
        is_minor=payload.is_minor,
        guardian_consent_verified=payload.guardian_consent_verified,
    )
    db.add(user)
    await db.flush()
    db.add(
        Profile(
            user_id=user.id,
            display_name=payload.display_name,
            preferred_language=payload.preferred_language,
        )
    )
    db.add(Passport(user_id=user.id, public_slug=f"u-{user.id[:8]}"))
    db.add(ConsentRecord(user_id=user.id, consent_type="privacy", granted=payload.privacy_consent))
    await write_audit_log(
        db, action="user.register_email", resource_type="user", resource_id=user.id,
        actor_id=user.id, ip=request.client.host if request.client else None,
    )
    return await _issue_tokens(db, response, user)


@router.post("/login", response_model=TokenOut, dependencies=[Depends(rate_limit_dep("auth", 20))])
async def login(
    payload: LoginIn,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenOut:
    res = await db.execute(select(User).where(User.email == payload.email.lower(), User.is_active.is_(True)))
    user = res.scalar_one_or_none()
    if not user or not user.password_hash or not verify_password(payload.password, user.password_hash):
        raise AppError("INVALID_CREDENTIALS", "Invalid email or password", status.HTTP_401_UNAUTHORIZED)
    await write_audit_log(
        db, action="user.login", resource_type="user", resource_id=user.id,
        actor_id=user.id, ip=request.client.host if request.client else None,
    )
    return await _issue_tokens(db, response, user)


@router.post("/refresh", response_model=TokenOut)
async def refresh_tokens(
    payload: RefreshIn,
    response: Response,
    sb_refresh_token: str | None = Cookie(default=None),
    db: AsyncSession = Depends(get_db),
) -> TokenOut:
    raw = payload.refresh_token or sb_refresh_token
    if not raw:
        raise AppError("MISSING_REFRESH", "Refresh token missing", status.HTTP_401_UNAUTHORIZED)
    try:
        decoded = decode_token(raw)
    except Exception as exc:
        raise AppError("INVALID_REFRESH", "Invalid or expired refresh token", status.HTTP_401_UNAUTHORIZED) from exc
    if decoded.get("type") != "refresh":
        raise AppError("INVALID_TOKEN_TYPE", "Refresh token required", status.HTTP_401_UNAUTHORIZED)

    res = await db.execute(select(User).where(User.id == decoded.get("sub"), User.is_active.is_(True)))
    user = res.scalar_one_or_none()
    if not user or user.refresh_token_jti != decoded.get("jti"):
        raise AppError("REVOKED_REFRESH", "Refresh token has been rotated or revoked", status.HTTP_401_UNAUTHORIZED)
    return await _issue_tokens(db, response, user)


@router.post("/logout")
async def logout(
    response: Response,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    user.refresh_token_jti = None
    await db.commit()
    response.delete_cookie("sb_access_token", path="/")
    response.delete_cookie("sb_refresh_token", path="/")
    return {"status": "logged_out"}
