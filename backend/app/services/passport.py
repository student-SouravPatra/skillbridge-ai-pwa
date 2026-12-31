"""Tamper-evident Skill Passport hashing, signing, and verification service."""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from datetime import datetime
from typing import Any

from app.core.config import get_settings


def canonical_payload_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def build_credential_payload(
    *,
    verification_code: str,
    user_id: str,
    skill_slug: str,
    level: str,
    mastery_score: float,
    issued_at: datetime,
) -> dict[str, Any]:
    return {
        "v": 1,
        "code": verification_code,
        "subject_ref": hashlib.sha256(user_id.encode("utf-8")).hexdigest()[:16],
        "skill": skill_slug,
        "level": level,
        "mastery": round(mastery_score, 3),
        "issued_at": issued_at.replace(microsecond=0).isoformat(),
    }


def sign_credential_payload(payload: dict[str, Any]) -> tuple[str, str, str]:
    """Return (payload_hash_hex, signature_hex, key_id)."""
    settings = get_settings()
    canonical = canonical_payload_json(payload).encode("utf-8")
    payload_hash = hashlib.sha256(canonical).hexdigest()
    signature = hmac.new(
        settings.passport_signing_secret.encode("utf-8"),
        payload_hash.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return payload_hash, signature, settings.passport_key_id


def verify_credential_signature(payload_hash: str, signature: str) -> bool:
    """Verify HMAC-SHA256 signature in constant time."""
    settings = get_settings()
    expected = hmac.new(
        settings.passport_signing_secret.encode("utf-8"),
        payload_hash.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def generate_verification_code() -> str:
    return f"SB-{secrets.token_hex(4).upper()}-{secrets.token_hex(3).upper()}"
