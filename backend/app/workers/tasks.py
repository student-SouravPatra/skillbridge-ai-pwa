"""Background tasks: lesson re-indexing, quiet-hours notification dispatch, periodic cleanup."""

from __future__ import annotations

import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from app.workers.celery_app import celery_app

logger = logging.getLogger("skillbridge.worker")
IST = ZoneInfo("Asia/Kolkata")


def is_within_quiet_hours(hour: int, start: int, end: int) -> bool:
    """Return True if local hour falls inside quiet hours (handles overnight windows)."""
    if start == end:
        return False
    if start < end:
        return start <= hour < end
    return hour >= start or hour < end


@celery_app.task(name="skillbridge.send_notification_mock")
def send_notification_mock(
    user_id: str,
    channel: str,
    title: str,
    quiet_start: int = 21,
    quiet_end: int = 8,
) -> dict[str, str]:
    now_hour = datetime.now(IST).hour
    if is_within_quiet_hours(now_hour, quiet_start, quiet_end):
        logger.info("Deferred notification for %s due to quiet hours", user_id)
        return {"status": "deferred_quiet_hours", "channel": channel}
    logger.info("Mock dispatched [%s] notification to %s: %s", channel, user_id, title)
    return {"status": "sent_mock", "channel": channel}


@celery_app.task(name="skillbridge.reindex_rag_stub")
def reindex_rag_stub(lesson_id: str) -> dict[str, str]:
    logger.info("Queued RAG re-index for lesson %s", lesson_id)
    return {"status": "queued", "lesson_id": lesson_id}
