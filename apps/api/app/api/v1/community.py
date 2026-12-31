"""Community study groups, mentor Q&A, peer skill swap, moderation report & block tools."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.safety import check_toxicity
from app.core.errors import AppError
from app.core.rbac import get_current_user, get_optional_user
from app.db.session import get_db
from app.models.entities import Group, GroupMembership, Message, Profile, Report, User, UserBlock
from app.schemas.all import BlockIn, GroupCreateIn, MessageIn, ReportIn

router = APIRouter(prefix="/community", tags=["community"])


@router.get("/groups")
async def list_groups(
    skill_swap_only: bool = False,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    stmt = select(Group).where(Group.cohort_code.is_(None)).order_by(Group.created_at.desc())
    if skill_swap_only:
        stmt = stmt.where(Group.is_skill_swap.is_(True))
    groups = (await db.execute(stmt)).scalars().all()
    mems = (await db.execute(select(GroupMembership))).scalars().all()
    counts: dict[str, int] = {}
    for m in mems:
        counts[m.group_id] = counts.get(m.group_id, 0) + 1
    return {
        "items": [
            {
                "id": g.id,
                "name": g.name,
                "description": g.description,
                "language_code": g.language_code,
                "city": g.city,
                "is_skill_swap": g.is_skill_swap,
                "member_count": counts.get(g.id, 1),
            }
            for g in groups
        ]
    }


@router.post("/groups", status_code=201)
async def create_group(
    payload: GroupCreateIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    if check_toxicity(payload.name + " " + payload.description):
        raise AppError("CONTENT_FLAGGED", "Group details contain disallowed text", status.HTTP_400_BAD_REQUEST)
    grp = Group(
        name=payload.name,
        description=payload.description,
        skill_id=payload.skill_id,
        language_code=payload.language_code,
        city=payload.city,
        is_skill_swap=payload.is_skill_swap,
        created_by=user.id,
    )
    db.add(grp)
    await db.flush()
    db.add(GroupMembership(group_id=grp.id, user_id=user.id, member_role="owner"))
    await db.commit()
    return {"id": grp.id, "name": grp.name, "is_skill_swap": grp.is_skill_swap}


@router.get("/groups/{group_id}/messages")
async def list_group_messages(
    group_id: str,
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    blocked_ids: set[str] = set()
    if user:
        brows = (await db.execute(select(UserBlock).where(UserBlock.blocker_id == user.id))).scalars().all()
        blocked_ids = {b.blocked_id for b in brows}
    msgs = (
        await db.execute(
            select(Message)
            .where(Message.group_id == group_id, Message.is_blocked.is_(False))
            .order_by(Message.created_at.asc())
        )
    ).scalars().all()
    profiles = {p.user_id: p.display_name for p in (await db.execute(select(Profile))).scalars().all()}
    return {
        "items": [
            {
                "id": m.id,
                "sender_id": m.sender_id,
                "sender_name": profiles.get(m.sender_id, "Learner"),
                "body": m.body,
                "is_flagged": m.is_flagged,
                "created_at": m.created_at.isoformat(),
            }
            for m in msgs
            if m.sender_id not in blocked_ids
        ]
    }


@router.post("/groups/{group_id}/messages", status_code=201)
async def post_group_message(
    group_id: str,
    payload: MessageIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    grp = await db.get(Group, group_id)
    if not grp:
        raise AppError("NOT_FOUND", "Group not found", status.HTTP_404_NOT_FOUND)
    flagged = check_toxicity(payload.body)
    msg = Message(
        group_id=grp.id,
        sender_id=user.id,
        body=payload.body.strip(),
        is_flagged=flagged,
        is_blocked=flagged,
    )
    db.add(msg)
    await db.commit()
    if flagged:
        return {"status": "held_for_moderation", "message_id": msg.id}
    return {"status": "posted", "message_id": msg.id}


@router.post("/report", status_code=201)
async def create_report(
    payload: ReportIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    rep = Report(
        reporter_id=user.id,
        target_type=payload.target_type,
        target_id=payload.target_id,
        reason=payload.reason,
        status="open",
    )
    db.add(rep)
    await db.commit()
    return {"status": "reported", "report_id": rep.id}


@router.post("/block", status_code=201)
async def block_user(
    payload: BlockIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    existing = (
        await db.execute(
            select(UserBlock).where(
                UserBlock.blocker_id == user.id, UserBlock.blocked_id == payload.blocked_id
            )
        )
    ).scalar_one_or_none()
    if not existing:
        db.add(UserBlock(blocker_id=user.id, blocked_id=payload.blocked_id))
        await db.commit()
    return {"status": "blocked", "blocked_id": payload.blocked_id}
