"""PII-redacted audit logging helper."""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import redact_obj
from app.core.security import hash_ip
from app.models.entities import AuditLog


async def write_audit_log(
    db: AsyncSession,
    *,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    actor_id: str | None = None,
    model_version: str | None = None,
    metadata: dict[str, Any] | None = None,
    ip: str | None = None,
) -> None:
    entry = AuditLog(
        actor_id=actor_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        model_version=model_version,
        metadata_redacted=redact_obj(metadata or {}),
        ip_hash=hash_ip(ip),
    )
    db.add(entry)
    await db.flush()
