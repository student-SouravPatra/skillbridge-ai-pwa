"""Admin CMS (AI-assisted lesson drafting + mandatory human review), reports & audit logs."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.rag import index_lesson_chunks
from app.core.audit import write_audit_log
from app.core.errors import AppError
from app.core.rbac import require_roles
from app.db.session import get_db
from app.models.entities import AuditLog, Lesson, Report, User
from app.schemas.all import AdminAIDraftIn, AdminLessonCreateIn, ReportResolveIn

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/lessons")
async def admin_list_lessons(
    _: User = Depends(require_roles("admin", "mentor")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (await db.execute(select(Lesson).order_by(Lesson.updated_at.desc()))).scalars().all()
    return {
        "items": [
            {
                "id": r.id,
                "slug": r.slug,
                "mode": r.mode,
                "status": r.status,
                "ai_drafted": r.ai_drafted,
                "title_en": (r.content_i18n.get("en") or {}).get("title", r.slug),
                "reviewer_id": r.reviewer_id,
            }
            for r in rows
        ]
    }


@router.post("/lessons/ai-draft")
async def ai_draft_lesson(
    payload: AdminAIDraftIn,
    user: User = Depends(require_roles("admin", "mentor")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Generate a structured lesson draft flagged strictly for mandatory human review."""
    await write_audit_log(
        db, action="admin.ai_draft_lesson", resource_type="lesson",
        actor_id=user.id, model_version="cms-draft-helper-v1",
        metadata={"topic": payload.topic, "mode": payload.mode},
    )
    await db.commit()
    return {
        "ai_drafted": True,
        "requires_human_review": True,
        "draft": {
            "title_en": payload.topic.title(),
            "summary_en": f"Practical {payload.mode}-level guide to {payload.topic} tailored for {payload.trade} work.",
            "steps_en": [
                f"Introduce {payload.topic} in plain everyday language with one short example.",
                "Demonstrate the exact safety or quality check step-by-step.",
                "Have the learner repeat the rule aloud and complete the practice task.",
            ],
            "practical_task_en": f"Apply {payload.topic} once today and note what improved.",
        },
    }


@router.post("/lessons", status_code=201)
async def create_cms_lesson(
    payload: AdminLessonCreateIn,
    user: User = Depends(require_roles("admin", "mentor")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    existing = (await db.execute(select(Lesson).where(Lesson.slug == payload.slug))).scalar_one_or_none()
    if existing:
        raise AppError("SLUG_EXISTS", "Lesson slug already exists", status.HTTP_409_CONFLICT)
    # AI-drafted lessons MUST enter in_review and cannot auto-publish
    initial_status = "in_review" if payload.ai_drafted else "draft"
    lesson = Lesson(
        slug=payload.slug,
        skill_id=payload.skill_id,
        mode=payload.mode,
        order_index=payload.order_index,
        duration_minutes=payload.duration_minutes,
        status=initial_status,
        ai_drafted=payload.ai_drafted,
        author_id=user.id,
        content_i18n={
            "en": {
                "title": payload.title_en,
                "summary": payload.summary_en,
                "steps": payload.steps_en,
                "trade_examples": {"general": payload.practical_task_en},
                "practical_task": payload.practical_task_en,
            }
        },
    )
    db.add(lesson)
    await db.commit()
    return {"id": lesson.id, "slug": lesson.slug, "status": lesson.status}


@router.post("/lessons/{lesson_id}/approve")
async def approve_lesson(
    lesson_id: str,
    user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    lesson = await db.get(Lesson, lesson_id)
    if not lesson:
        raise AppError("NOT_FOUND", "Lesson not found", status.HTTP_404_NOT_FOUND)
    lesson.status = "published"
    lesson.reviewer_id = user.id
    await index_lesson_chunks(db, lesson, languages=["en"])
    await write_audit_log(
        db, action="admin.lesson_approved", resource_type="lesson", resource_id=lesson.id,
        actor_id=user.id,
    )
    await db.commit()
    return {"status": "published", "lesson_id": lesson.id}


@router.get("/reports")
async def list_reports(
    _: User = Depends(require_roles("admin", "mentor")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (await db.execute(select(Report).order_by(Report.created_at.desc()))).scalars().all()
    return {
        "items": [
            {
                "id": r.id,
                "target_type": r.target_type,
                "target_id": r.target_id,
                "reason": r.reason,
                "status": r.status,
                "moderator_note": r.moderator_note,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }


@router.patch("/reports/{report_id}")
async def resolve_report(
    report_id: str,
    payload: ReportResolveIn,
    user: User = Depends(require_roles("admin", "mentor")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    rep = await db.get(Report, report_id)
    if not rep:
        raise AppError("NOT_FOUND", "Report not found", status.HTTP_404_NOT_FOUND)
    rep.status = payload.status
    rep.moderator_note = payload.moderator_note
    await write_audit_log(
        db, action="admin.report_resolved", resource_type="report", resource_id=rep.id, actor_id=user.id
    )
    await db.commit()
    return {"status": rep.status, "report_id": rep.id}


@router.get("/audit-logs")
async def list_audit_logs(
    _: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (
        await db.execute(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(100))
    ).scalars().all()
    return {
        "items": [
            {
                "id": r.id,
                "action": r.action,
                "resource_type": r.resource_type,
                "resource_id": r.resource_id,
                "model_version": r.model_version,
                "metadata_redacted": r.metadata_redacted,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }
