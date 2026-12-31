"""NGO / Government dashboard: cohorts, bulk onboarding, anonymized analytics & mock UPI stipends."""

from __future__ import annotations

import secrets
from typing import Any

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.core.rbac import require_roles
from app.db.session import get_db
from app.models.entities import (
    Credential,
    Group,
    GroupMembership,
    MasteryState,
    Passport,
    Profile,
    Stipend,
    User,
)
from app.schemas.all import BulkOnboardIn, CohortCreateIn, StipendCreateIn

router = APIRouter(prefix="/ngo", tags=["ngo"])


@router.post("/cohorts", status_code=201)
async def create_cohort(
    payload: CohortCreateIn,
    user: User = Depends(require_roles("ngo_admin", "admin")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    existing = (await db.execute(select(Group).where(Group.cohort_code == payload.cohort_code))).scalar_one_or_none()
    if existing:
        raise AppError("COHORT_EXISTS", "Cohort code already exists", status.HTTP_409_CONFLICT)
    grp = Group(
        name=payload.name,
        description=payload.description,
        cohort_code=payload.cohort_code.upper(),
        city=payload.city,
        language_code=payload.language_code,
        created_by=user.id,
    )
    db.add(grp)
    await db.flush()
    db.add(GroupMembership(group_id=grp.id, user_id=user.id, member_role="admin"))
    await db.commit()
    return {"id": grp.id, "cohort_code": grp.cohort_code, "name": grp.name}


@router.get("/cohorts")
async def list_cohorts(
    _: User = Depends(require_roles("ngo_admin", "admin")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    groups = (await db.execute(select(Group).where(Group.cohort_code.is_not(None)))).scalars().all()
    mems = (await db.execute(select(GroupMembership))).scalars().all()
    stipends = (await db.execute(select(Stipend))).scalars().all()
    mcount: dict[str, int] = {}
    scount: dict[str, int] = {}
    for m in mems:
        mcount[m.group_id] = mcount.get(m.group_id, 0) + 1
    for s in stipends:
        scount[s.cohort_group_id] = scount.get(s.cohort_group_id, 0) + s.amount_inr
    return {
        "items": [
            {
                "id": g.id,
                "name": g.name,
                "cohort_code": g.cohort_code,
                "city": g.city,
                "language_code": g.language_code,
                "member_count": mcount.get(g.id, 0),
                "stipends_disbursed_inr": scount.get(g.id, 0),
            }
            for g in groups
        ]
    }


@router.post("/cohorts/{cohort_id}/bulk-onboard")
async def bulk_onboard_learners(
    cohort_id: str,
    payload: BulkOnboardIn,
    _: User = Depends(require_roles("ngo_admin", "admin")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    grp = await db.get(Group, cohort_id)
    if not grp or not grp.cohort_code:
        raise AppError("NOT_FOUND", "Cohort not found", status.HTTP_404_NOT_FOUND)
    added = 0
    for row in payload.learners[:100]:
        phone = row.get("phone", "").strip()
        if not phone:
            continue
        user = (await db.execute(select(User).where(User.phone_e164 == phone))).scalar_one_or_none()
        if not user:
            user = User(phone_e164=phone, role="learner")
            db.add(user)
            await db.flush()
            db.add(
                Profile(
                    user_id=user.id,
                    display_name=row.get("name", "Learner")[:120],
                    city=row.get("city", grp.city),
                    preferred_language=grp.language_code,
                )
            )
            db.add(Passport(user_id=user.id, public_slug=f"c-{user.id[:8]}"))
        existing_mem = (
            await db.execute(
                select(GroupMembership).where(
                    GroupMembership.group_id == grp.id, GroupMembership.user_id == user.id
                )
            )
        ).scalar_one_or_none()
        if not existing_mem:
            db.add(GroupMembership(group_id=grp.id, user_id=user.id, member_role="member"))
            added += 1
    await db.commit()
    return {"status": "onboarded", "added_count": added, "cohort_code": grp.cohort_code}


@router.get("/cohorts/{cohort_id}/analytics")
async def get_cohort_analytics_anonymized(
    cohort_id: str,
    _: User = Depends(require_roles("ngo_admin", "admin")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Return anonymized aggregate cohort impact metrics (no PII exposed)."""
    grp = await db.get(Group, cohort_id)
    if not grp:
        raise AppError("NOT_FOUND", "Cohort not found", status.HTTP_404_NOT_FOUND)
    mems = (
        await db.execute(
            select(GroupMembership).where(
                GroupMembership.group_id == cohort_id, GroupMembership.member_role == "member"
            )
        )
    ).scalars().all()
    user_ids = [m.user_id for m in mems]
    masteries = (
        await db.execute(select(MasteryState).where(MasteryState.user_id.in_(user_ids)))
    ).scalars().all() if user_ids else []
    creds = (
        await db.execute(select(Credential).where(Credential.user_id.in_(user_ids)))
    ).scalars().all() if user_ids else []
    stipends = (
        await db.execute(select(Stipend).where(Stipend.cohort_group_id == cohort_id))
    ).scalars().all()

    avg_mastery = round(sum(m.p_known for m in masteries) / len(masteries), 3) if masteries else 0.0
    total_lessons = sum(m.lessons_completed for m in masteries)
    return {
        "cohort_name": grp.name,
        "cohort_code": grp.cohort_code,
        "anonymized": True,
        "total_learners": len(user_ids),
        "total_lessons_completed": total_lessons,
        "average_mastery_p_known": avg_mastery,
        "credentials_issued": len(creds),
        "total_stipends_inr": sum(s.amount_inr for s in stipends),
        "stipend_records": [
            {"amount_inr": s.amount_inr, "milestone": s.milestone, "upi_ref_mock": s.upi_ref_mock, "status": s.status}
            for s in stipends
        ],
    }


@router.post("/stipends", status_code=201)
async def issue_mock_stipend(
    payload: StipendCreateIn,
    _: User = Depends(require_roles("ngo_admin", "admin")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """P2 mock UPI stipend disbursement record for sponsored cohorts."""
    ref = f"UPI-MOCK-{secrets.token_hex(4).upper()}"
    row = Stipend(
        cohort_group_id=payload.cohort_group_id,
        user_id=payload.user_id,
        amount_inr=payload.amount_inr,
        milestone=payload.milestone,
        upi_ref_mock=ref,
        status="disbursed",
    )
    db.add(row)
    await db.commit()
    return {"status": "disbursed_mock", "upi_ref_mock": ref, "amount_inr": payload.amount_inr}
