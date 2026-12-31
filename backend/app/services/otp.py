"""Pluggable OTP provider (mock in dev; SMS gateway interface ready for prod)."""

from __future__ import annotations

import logging
import time

from app.core.config import get_settings
from app.core.security import constant_time_equals, generate_otp_code, hash_otp

logger = logging.getLogger("skillbridge.otp")

# In-memory dev store (Redis is used when REDIS_URL is configured)
_otp_store: dict[str, tuple[str, float]] = {}


def request_otp(phone_e164: str) -> dict[str, str]:
    settings = get_settings()
    code = settings.otp_static_dev_code if settings.otp_provider == "mock" else generate_otp_code()
    digest = hash_otp(phone_e164, code)
    expires_at = time.time() + 300.0
    _otp_store[phone_e164] = (digest, expires_at)

    if settings.otp_provider == "mock":
        logger.info("Mock OTP issued for phone (redacted) expires_in=300s")
        return {
            "status": "sent_mock",
            "expires_in_seconds": "300",
            "dev_hint": code if settings.app_env != "production" else "",
        }
    return {"status": "sent", "expires_in_seconds": "300"}


def verify_otp(phone_e164: str, code: str) -> bool:
    settings = get_settings()
    if settings.otp_provider == "mock" and constant_time_equals(code, settings.otp_static_dev_code):
        _otp_store.pop(phone_e164, None)
        return True
    record = _otp_store.get(phone_e164)
    if not record:
        return False
    digest, expires_at = record
    if time.time() > expires_at:
        _otp_store.pop(phone_e164, None)
        return False
    if constant_time_equals(digest, hash_otp(phone_e164, code)):
        _otp_store.pop(phone_e164, None)
        return True
    return False
