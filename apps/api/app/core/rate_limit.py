"""Sliding-window rate limiter using Redis when configured, else process memory."""

from __future__ import annotations

import time
from collections import defaultdict, deque

from fastapi import Request, status

from app.core.config import get_settings
from app.core.errors import AppError

_memory_windows: dict[str, deque[float]] = defaultdict(deque)
_redis_client = None


def _get_redis():
    global _redis_client
    settings = get_settings()
    if not settings.redis_url:
        return None
    if _redis_client is None:
        try:
            import redis

            _redis_client = redis.Redis.from_url(
                settings.redis_url, socket_connect_timeout=1.0, socket_timeout=1.0, decode_responses=True
            )
            _redis_client.ping()
        except Exception:
            _redis_client = False
    return _redis_client if _redis_client else None


def check_rate_limit(key: str, limit_per_minute: int) -> None:
    """Raise 429 AppError if key exceeded limit_per_minute within the last 60s."""
    settings = get_settings()
    if not settings.rate_limit_enabled or settings.app_env == "test":
        return

    now = time.time()
    window_start = now - 60.0
    client = _get_redis()
    if client is not None:
        try:
            rkey = f"rl:{key}"
            pipe = client.pipeline()
            pipe.zremrangebyscore(rkey, 0, window_start)
            pipe.zadd(rkey, {f"{now:.6f}": now})
            pipe.zcard(rkey)
            pipe.expire(rkey, 70)
            _, _, count, _ = pipe.execute()
            if int(count) > limit_per_minute:
                raise AppError(
                    "RATE_LIMITED",
                    "Too many requests. Please slow down and try again shortly.",
                    status.HTTP_429_TOO_MANY_REQUESTS,
                )
            return
        except AppError:
            raise
        except Exception:  # noqa: S110
            pass

    q = _memory_windows[key]
    while q and q[0] < window_start:
        q.popleft()
    if len(q) >= limit_per_minute:
        raise AppError(
            "RATE_LIMITED",
            "Too many requests. Please slow down and try again shortly.",
            status.HTTP_429_TOO_MANY_REQUESTS,
        )
    q.append(now)


def rate_limit_dep(bucket: str, limit_per_minute: int):
    async def _dep(request: Request) -> None:
        ip = request.client.host if request.client else "unknown"
        check_rate_limit(f"{bucket}:{ip}", limit_per_minute)

    return _dep
