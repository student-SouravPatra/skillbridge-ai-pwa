"""FastAPI application factory for SkillBridge AI."""

from __future__ import annotations

import logging
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.api.v1 import (
    admin,
    auth,
    career,
    community,
    employer,
    health,
    jobs,
    lessons,
    mastery,
    ngo,
    passport,
    quiz,
    sync,
    tutor,
    users,
)
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.db.base import Base
from app.db.session import get_engine

logger = logging.getLogger("skillbridge.http")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(settings.log_level)
    logger.info("Starting %s in %s mode", settings.app_name, settings.app_env)
    # Ensure schema exists in SQLite dev/test mode (PostgreSQL uses Alembic in Docker)
    if settings.database_url.startswith("sqlite") and settings.app_env != "production":
        engine = get_engine()
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    # Pre-warm GBDT job matcher outside hot request path
    from app.ai.job_matcher import warm_job_matcher

    matcher_ver = warm_job_matcher()
    logger.info("Job matcher ready: %s", matcher_ver)
    yield
    logger.info("Shutting down %s", settings.app_name)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="SkillBridge AI API",
        version="0.1.0",
        description=(
            "Free-core, offline-first, voice-first AI mentor & local work API. "
            "DPDP Act (India) aware with tamper-evident Skill Passports."
        ),
        openapi_url=f"{settings.api_v1_prefix}/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(GZipMiddleware, minimum_size=500)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-Id", "X-CSRF-Token"],
    )

    @app.middleware("http")
    async def security_and_logging_middleware(request: Request, call_next) -> Response:
        req_id = request.headers.get("X-Request-Id") or str(uuid.uuid4())
        request.state.request_id = req_id
        started = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - started) * 1000, 2)

        response.headers["X-Request-Id"] = req_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "microphone=(self), geolocation=(self), camera=()"
        response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"

        if not request.url.path.endswith("/health"):
            logger.info(
                "http_request",
                extra={
                    "request_id": req_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": duration_ms,
                },
            )
        return response

    register_exception_handlers(app)

    prefix = settings.api_v1_prefix
    for mod in (
        health,
        auth,
        users,
        lessons,
        quiz,
        mastery,
        tutor,
        passport,
        jobs,
        employer,
        career,
        community,
        ngo,
        admin,
        sync,
    ):
        app.include_router(mod.router, prefix=prefix)

    return app


app = create_app()
