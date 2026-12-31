"""Employer dashboard: org profile, post jobs, search candidates by verified skills, messaging."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings import get_embedding_provider
from app.core.errors import AppError
from app.core.rbac import require_roles
from app.db.session import get_db
from app.models.entities import (
    Application,
    Credential,
    Employer,
    Job,
    Message,
    Passport,
    Profile,
    Skill,
    User,
)
from app.schemas.all import ApplicationStatusIn, EmployerProfileIn, JobCreateIn, MessageIn

router = APIRouter(prefix="/employer", tags=["employer"])


@router.post("/profile")
async def upsert_employer_profile(
    payload: EmployerProfileIn,
    user: User = Depends(require_roles("employer", "admin")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    emp = (await db.execute(select(Employer).where(Employer.user_id == user.id))).scalar_one_or_none()
    if emp:
        emp.org_name = payload.org_name
        emp.org_type = payload.org_type
        emp.city = payload.city
        emp.state = payload.state
        emp.description = payload.description
    else:
        emp = Employer(
            user_id=user.id,
            org_name=payload.org_name,
            org_type=payload.org_type,
            city=payload.city,
            state=payload.state,
            contact_email=user.email or "",
            description=payload.description,
        )
        db.add(emp)
    await db.commit()
    return {"status": "saved", "employer_id": emp.id, "org_name": emp.org_name}


@router.post("/jobs", status_code=201)
async def create_job(
    payload: JobCreateIn,
    user: User = Depends(require_roles("employer", "admin")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    emp = (await db.execute(select(Employer).where(Employer.user_id == user.id))).scalar_one_or_none()
    if not emp:
        emp = Employer(
            user_id=user.id, org_name="Local Business", org_type="small_business",
            city=payload.city, state=payload.state, contact_email=user.email or "",
        )
        db.add(emp)
        await db.flush()

    embedder = get_embedding_provider()
    job = Job(
        employer_id=emp.id,
        title=payload.title,
        description=payload.description,
        job_type=payload.job_type,
        city=payload.city,
        state=payload.state,
        remote_allowed=payload.remote_allowed,
        pay_min_inr=payload.pay_min_inr,
        pay_max_inr=payload.pay_max_inr,
        pay_period=payload.pay_period,
        required_skill_ids=payload.required_skill_ids,
        language_codes=payload.language_codes,
        mode_level=payload.mode_level,
        embedding=embedder.embed(f"{payload.title} {payload.description}"),
    )
    db.add(job)
    await db.commit()
    return {"status": "created", "job_id": job.id, "title": job.title}


@router.get("/jobs")
async def list_employer_jobs(
    user: User = Depends(require_roles("employer", "admin")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    emp = (await db.execute(select(Employer).where(Employer.user_id == user.id))).scalar_one_or_none()
    if not emp:
        return {"items": []}
    jobs = (await db.execute(select(Job).where(Job.employer_id == emp.id).order_by(Job.created_at.desc()))).scalars().all()
    apps = (await db.execute(select(Application))).scalars().all()
    count_map: dict[str, int] = {}
    for a in apps:
        count_map[a.job_id] = count_map.get(a.job_id, 0) + 1
    return {
        "org_name": emp.org_name,
        "items": [
            {
                "id": j.id,
                "title": j.title,
                "city": j.city,
                "job_type": j.job_type,
                "mode_level": j.mode_level,
                "applicants_count": count_map.get(j.id, 0),
                "is_active": j.is_active,
            }
            for j in jobs
        ],
    }


@router.get("/candidates")
async def search_verified_candidates(
    skill_slug: str | None = None,
    city: str | None = None,
    _: User = Depends(require_roles("employer", "admin", "ngo_admin")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    skills = (await db.execute(select(Skill))).scalars().all()
    skill_by_id = {s.id: s for s in skills}
    target_skill_ids = {s.id for s in skills if s.slug == skill_slug} if skill_slug else None

    creds = (await db.execute(select(Credential).where(Credential.revoked_at.is_(None)))).scalars().all()
    by_user: dict[str, list[Credential]] = {}
    for c in creds:
        if target_skill_ids and c.skill_id not in target_skill_ids:
            continue
        by_user.setdefault(c.user_id, []).append(c)

    items = []
    for uid, ucreds in by_user.items():
        passport = (await db.execute(select(Passport).where(Passport.user_id == uid))).scalar_one_or_none()
        if passport and not passport.share_enabled:
            continue
        profile = (await db.execute(select(Profile).where(Profile.user_id == uid))).scalar_one_or_none()
        if city and profile and city.strip().lower() not in profile.city.lower():
            continue
        items.append({
            "user_id": uid,
            "display_name": profile.display_name if profile else "Learner",
            "city": profile.city if profile else "",
            "state": profile.state if profile else "",
            "preferred_language": profile.preferred_language if profile else "en",
            "verified_skills": [
                {
                    "skill_slug": skill_by_id[c.skill_id].slug if c.skill_id in skill_by_id else "",
                    "title": c.title_i18n.get("en", ""),
                    "level": c.level,
                    "verification_code": c.verification_code,
                }
                for c in ucreds
            ],
        })
    return {"items": items, "total": len(items)}


@router.post("/messages", status_code=201)
async def send_candidate_message(
    payload: MessageIn,
    user: User = Depends(require_roles("employer", "admin", "mentor")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    if not payload.recipient_id:
        raise AppError("RECIPIENT_REQUIRED", "recipient_id is required", status.HTTP_400_BAD_REQUEST)
    msg = Message(sender_id=user.id, recipient_id=payload.recipient_id, body=payload.body)
    db.add(msg)
    await db.commit()
    return {"status": "sent", "message_id": msg.id}


@router.patch("/applications/{application_id}")
async def update_application_status(
    application_id: str,
    payload: ApplicationStatusIn,
    user: User = Depends(require_roles("employer", "admin")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    app_row = await db.get(Application, application_id)
    if not app_row:
        raise AppError("NOT_FOUND", "Application not found", status.HTTP_404_NOT_FOUND)
    job = await db.get(Job, app_row.job_id)
    emp = (await db.execute(select(Employer).where(Employer.user_id == user.id))).scalar_one_or_none()
    if user.role != "admin" and (not job or not emp or job.employer_id != emp.id):
        raise AppError("FORBIDDEN", "You can only manage applications for your own jobs", status.HTTP_403_FORBIDDEN)
    app_row.status = payload.status
    await db.commit()
    return {"status": app_row.status, "application_id": app_row.id}
