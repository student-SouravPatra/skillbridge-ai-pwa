"""Local opportunity board with explainable ML job matching, applications & appeals."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.job_matcher import score_job_match
from app.core.errors import AppError
from app.core.rbac import get_current_user, get_optional_user
from app.db.session import get_db
from app.models.entities import (
    Application,
    Credential,
    Employer,
    Job,
    MasteryState,
    Profile,
    Skill,
    User,
)
from app.schemas.all import JobAppealIn, JobApplyIn

router = APIRouter(prefix="/jobs", tags=["jobs"])


async def _load_user_matching_ctx(db: AsyncSession, user: User | None) -> tuple[dict[str, float], set[str], str, str, str, str]:
    if not user:
        return {}, set(), "", "", "beginner", "general"
    profile = (await db.execute(select(Profile).where(Profile.user_id == user.id))).scalar_one_or_none()
    masteries = (await db.execute(select(MasteryState).where(MasteryState.user_id == user.id))).scalars().all()
    creds = (await db.execute(select(Credential).where(Credential.user_id == user.id, Credential.revoked_at.is_(None)))).scalars().all()
    return (
        {m.skill_id: m.p_known for m in masteries},
        {c.skill_id for c in creds},
        profile.city if profile else "",
        profile.state if profile else "",
        profile.current_mode if profile else "beginner",
        profile.trade if profile else "general",
    )


@router.get("")
async def list_jobs(
    city: str | None = None,
    mode: str | None = None,
    job_type: str | None = None,
    skill_slug: str | None = None,
    remote_only: bool = False,
    q: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=24, ge=1, le=50),
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    stmt = select(Job).where(Job.is_active.is_(True))
    if mode:
        stmt = stmt.where(Job.mode_level == mode)
    if job_type:
        stmt = stmt.where(Job.job_type == job_type)
    if remote_only:
        stmt = stmt.where(Job.remote_allowed.is_(True))
    if city:
        stmt = stmt.where(Job.city.ilike(f"%{city.strip()}%"))

    jobs = (await db.execute(stmt)).scalars().all()
    employers = {e.id: e for e in (await db.execute(select(Employer))).scalars().all()}
    skills = (await db.execute(select(Skill))).scalars().all()
    skill_titles = {s.id: (s.title_i18n.get("en") or s.slug) for s in skills}
    skill_slugs = {s.id: s.slug for s in skills}

    if skill_slug:
        target_ids = {s.id for s in skills if s.slug == skill_slug}
        jobs = [j for j in jobs if any(sid in target_ids for sid in (j.required_skill_ids or []))]
    if q:
        ql = q.strip().lower()
        jobs = [j for j in jobs if ql in j.title.lower() or ql in j.description.lower() or ql in j.city.lower()]

    u_mastery, u_creds, u_city, u_state, u_mode, u_trade = await _load_user_matching_ctx(db, user)

    enriched: list[dict[str, Any]] = []
    for job in jobs:
        match = score_job_match(
            user_skill_mastery=u_mastery,
            verified_skill_ids=u_creds,
            skill_titles_by_id=skill_titles,
            user_city=u_city,
            user_state=u_state,
            user_mode=u_mode,
            user_trade=u_trade,
            job_required_skill_ids=job.required_skill_ids or [],
            job_city=job.city,
            job_state=job.state,
            job_remote=job.remote_allowed,
            job_mode=job.mode_level,
            job_title=job.title,
            job_description=job.description,
            job_embedding=job.embedding,
        )
        emp = employers.get(job.employer_id)
        enriched.append({
            "id": job.id,
            "title": job.title,
            "description": job.description,
            "job_type": job.job_type,
            "city": job.city,
            "state": job.state,
            "remote_allowed": job.remote_allowed,
            "pay_min_inr": job.pay_min_inr,
            "pay_max_inr": job.pay_max_inr,
            "pay_period": job.pay_period,
            "mode_level": job.mode_level,
            "language_codes": job.language_codes,
            "required_skills": [
                {"id": sid, "slug": skill_slugs.get(sid, ""), "title": skill_titles.get(sid, sid)}
                for sid in (job.required_skill_ids or [])
            ],
            "employer_name": emp.org_name if emp else "Local Employer",
            "employer_verified": emp.verified if emp else False,
            "match_score": match.score,
            "match_explanation": match.explanation,
            "matched_skill_names": match.matched_skill_names,
            "model_version": match.model_version,
        })

    enriched.sort(key=lambda x: x["match_score"], reverse=True)
    total = len(enriched)
    start = (page - 1) * page_size
    return {
        "items": enriched[start : start + page_size],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    }


@router.get("/applications/me")
async def my_applications(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    apps = (
        await db.execute(
            select(Application).where(Application.user_id == user.id).order_by(Application.created_at.desc())
        )
    ).scalars().all()
    jobs = {j.id: j for j in (await db.execute(select(Job))).scalars().all()}
    return {
        "items": [
            {
                "id": a.id,
                "job_id": a.job_id,
                "job_title": jobs[a.job_id].title if a.job_id in jobs else "Role",
                "city": jobs[a.job_id].city if a.job_id in jobs else "",
                "status": a.status,
                "match_score": a.match_score,
                "explanation": a.explanation,
                "appeal_reason": a.appeal_reason,
                "created_at": a.created_at.isoformat(),
            }
            for a in apps
        ]
    }


@router.get("/{job_id}")
async def get_job_detail(
    job_id: str,
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    job = await db.get(Job, job_id)
    if not job:
        raise AppError("JOB_NOT_FOUND", "Job not found", status.HTTP_404_NOT_FOUND)
    emp = await db.get(Employer, job.employer_id)
    skills = {s.id: s for s in (await db.execute(select(Skill))).scalars().all()}
    skill_titles = {sid: (s.title_i18n.get("en") or s.slug) for sid, s in skills.items()}
    u_mastery, u_creds, u_city, u_state, u_mode, u_trade = await _load_user_matching_ctx(db, user)
    match = score_job_match(
        user_skill_mastery=u_mastery,
        verified_skill_ids=u_creds,
        skill_titles_by_id=skill_titles,
        user_city=u_city,
        user_state=u_state,
        user_mode=u_mode,
        user_trade=u_trade,
        job_required_skill_ids=job.required_skill_ids or [],
        job_city=job.city,
        job_state=job.state,
        job_remote=job.remote_allowed,
        job_mode=job.mode_level,
        job_title=job.title,
        job_description=job.description,
        job_embedding=job.embedding,
    )
    return {
        "id": job.id,
        "title": job.title,
        "description": job.description,
        "job_type": job.job_type,
        "city": job.city,
        "state": job.state,
        "remote_allowed": job.remote_allowed,
        "pay_min_inr": job.pay_min_inr,
        "pay_max_inr": job.pay_max_inr,
        "pay_period": job.pay_period,
        "mode_level": job.mode_level,
        "language_codes": job.language_codes,
        "employer_name": emp.org_name if emp else "Local Employer",
        "employer_verified": emp.verified if emp else False,
        "match_score": match.score,
        "match_explanation": match.explanation,
        "model_version": match.model_version,
    }


@router.post("/{job_id}/apply", status_code=201)
async def apply_to_job(
    job_id: str,
    payload: JobApplyIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    job = await db.get(Job, job_id)
    if not job or not job.is_active:
        raise AppError("JOB_NOT_FOUND", "Job not found or closed", status.HTTP_404_NOT_FOUND)
    existing = (
        await db.execute(select(Application).where(Application.job_id == job.id, Application.user_id == user.id))
    ).scalar_one_or_none()
    if existing:
        return {"status": "already_applied", "application_id": existing.id}

    skills = {s.id: (s.title_i18n.get("en") or s.slug) for s in (await db.execute(select(Skill))).scalars().all()}
    u_mastery, u_creds, u_city, u_state, u_mode, u_trade = await _load_user_matching_ctx(db, user)
    match = score_job_match(
        user_skill_mastery=u_mastery,
        verified_skill_ids=u_creds,
        skill_titles_by_id=skills,
        user_city=u_city,
        user_state=u_state,
        user_mode=u_mode,
        user_trade=u_trade,
        job_required_skill_ids=job.required_skill_ids or [],
        job_city=job.city,
        job_state=job.state,
        job_remote=job.remote_allowed,
        job_mode=job.mode_level,
        job_title=job.title,
        job_description=job.description,
        job_embedding=job.embedding,
    )
    app_row = Application(
        job_id=job.id,
        user_id=user.id,
        status="applied",
        match_score=match.score,
        explanation=match.explanation,
        cover_note=payload.cover_note,
    )
    db.add(app_row)
    await db.commit()
    return {
        "status": "applied",
        "application_id": app_row.id,
        "match_score": match.score,
        "explanation": match.explanation,
    }


@router.post("/applications/{application_id}/appeal")
async def appeal_application(
    application_id: str,
    payload: JobAppealIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    app_row = await db.get(Application, application_id)
    if not app_row or app_row.user_id != user.id:
        raise AppError("NOT_FOUND", "Application not found", status.HTTP_404_NOT_FOUND)
    app_row.status = "appealed"
    app_row.appeal_reason = payload.reason
    await db.commit()
    return {"status": "appealed", "application_id": app_row.id}
