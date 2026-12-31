"""FastAPI auth dependencies and Role-Based Access Control (RBAC)."""

from __future__ import annotations

from collections.abc import Callable

import jwt
from fastapi import Cookie, Depends, Header, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.core.security import decode_token
from app.db.session import get_db
from app.models.entities import User

ALL_ROLES = ("learner", "mentor", "employer", "ngo_admin", "admin")


def _extract_token(
    authorization: str | None = Header(default=None),
    sb_access_token: str | None = Cookie(default=None),
) -> str | None:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization.split(" ", 1)[1].strip()
    if sb_access_token:
        return sb_access_token
    return None


async def get_current_user(
    authorization: str | None = Header(default=None),
    sb_access_token: str | None = Cookie(default=None),
    db: AsyncSession = Depends(get_db),
) -> User:
    token = _extract_token(authorization, sb_access_token)
    if not token:
        raise AppError("UNAUTHORIZED", "Authentication required", status.HTTP_401_UNAUTHORIZED)
    try:
        payload = decode_token(token)
    except jwt.PyJWTError as exc:
        raise AppError("INVALID_TOKEN", "Invalid or expired token", status.HTTP_401_UNAUTHORIZED) from exc
    if payload.get("type") != "access":
        raise AppError("INVALID_TOKEN_TYPE", "Access token required", status.HTTP_401_UNAUTHORIZED)
    user_id = payload.get("sub")
    if not user_id:
        raise AppError("INVALID_TOKEN", "Malformed token", status.HTTP_401_UNAUTHORIZED)
    res = await db.execute(select(User).where(User.id == user_id, User.is_active.is_(True)))
    user = res.scalar_one_or_none()
    if not user:
        raise AppError("USER_NOT_FOUND", "Account not found or inactive", status.HTTP_401_UNAUTHORIZED)
    return user


async def get_optional_user(
    authorization: str | None = Header(default=None),
    sb_access_token: str | None = Cookie(default=None),
    db: AsyncSession = Depends(get_db),
) -> User | None:
    token = _extract_token(authorization, sb_access_token)
    if not token:
        return None
    try:
        payload = decode_token(token)
        if payload.get("type") != "access" or not payload.get("sub"):
            return None
        res = await db.execute(
            select(User).where(User.id == payload["sub"], User.is_active.is_(True))
        )
        return res.scalar_one_or_none()
    except jwt.PyJWTError:
        return None


def require_roles(*allowed_roles: str) -> Callable[..., User]:
    """Dependency enforcing that the authenticated user holds one of allowed_roles."""

    async def _checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_roles:
            raise AppError(
                "FORBIDDEN",
                f"Requires role: {', '.join(allowed_roles)}",
                status.HTTP_403_FORBIDDEN,
            )
        return user

    return _checker
