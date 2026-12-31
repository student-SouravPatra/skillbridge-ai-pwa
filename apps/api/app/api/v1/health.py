"""Health and readiness endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.core.config import get_settings

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
async def health_check() -> dict[str, str]:
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
        "env": settings.app_env,
        "version": "0.1.0",
    }


@router.get("/ready")
async def readiness_check() -> dict[str, str]:
    settings = get_settings()
    return {
        "status": "ready",
        "llm_provider": settings.llm_provider,
        "embedding_provider": settings.embedding_provider,
        "otp_provider": settings.otp_provider,
    }
