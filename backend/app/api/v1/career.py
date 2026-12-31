"""AI Career Coach: voice resume builder, PDF CV export, and mock interview feedback (P1)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rbac import get_current_user
from app.db.session import get_db
from app.models.entities import Credential, Profile, User
from app.schemas.all import CareerResumeTurnIn, InterviewAnswerIn, InterviewStartIn
from app.services.pdf_cv import generate_resume_pdf

router = APIRouter(prefix="/career", tags=["career"])


@router.post("/resume-turn")
async def update_resume_turn(
    payload: CareerResumeTurnIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    profile = (await db.execute(select(Profile).where(Profile.user_id == user.id))).scalar_one_or_none()
    if not profile:
        profile = Profile(user_id=user.id)
        db.add(profile)
    resume = dict(profile.resume_json or {})
    if payload.summary.strip():
        resume["summary"] = payload.summary.strip()
    if payload.experience_item.strip():
        exp = list(resume.get("experience", []))
        exp.append(payload.experience_item.strip())
        resume["experience"] = exp[-8:]
    if payload.project_item.strip():
        proj = list(resume.get("projects", []))
        proj.append(payload.project_item.strip())
        resume["projects"] = proj[-8:]
    profile.resume_json = resume
    await db.commit()
    return {"status": "saved", "resume_json": resume}


@router.get("/resume/pdf")
async def download_resume_pdf(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    profile = (await db.execute(select(Profile).where(Profile.user_id == user.id))).scalar_one_or_none()
    creds = (
        await db.execute(select(Credential).where(Credential.user_id == user.id, Credential.revoked_at.is_(None)))
    ).scalars().all()
    pdf_bytes = generate_resume_pdf(
        display_name=profile.display_name if profile else "SkillBridge Learner",
        city=profile.city if profile else "",
        state=profile.state if profile else "",
        trade=profile.trade if profile else "general",
        mode=profile.current_mode if profile else "beginner",
        goal=profile.goal if profile else "get_job",
        languages=[profile.preferred_language if profile else "en"],
        verified_skills=[
            {"title": c.title_i18n.get("en", "Verified Skill"), "level": c.level, "code": c.verification_code}
            for c in creds
        ],
        resume_data=profile.resume_json if profile else {},
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="skillbridge-cv.pdf"'},
    )


@router.post("/interview/start")
async def start_mock_interview(payload: InterviewStartIn) -> dict[str, Any]:
    questions = {
        "beginner": [
            f"Tell me briefly about yourself and why you want to work as a {payload.role_title}.",
            "A customer shows a screenshot saying they paid via UPI, but your phone shows no alert. What do you do?",
            "How do you stay calm and polite when a customer is unhappy about a delay?",
        ],
        "intermediate": [
            f"Describe one daily task in your work that you improved with digital tools for {payload.role_title}.",
            "How do you separate personal spending from business cash and UPI income?",
            "Tell me about a time you handled a customer complaint successfully.",
        ],
        "pro": [
            f"Walk me through one project you built that fits {payload.role_title}.",
            "How do you prevent AI hallucinations when building an automated business workflow?",
            "Explain a spreadsheet or coding problem you solved using the STAR method.",
        ],
    }
    return {
        "role_title": payload.role_title,
        "mode": payload.mode,
        "questions": questions.get(payload.mode, questions["beginner"]),
    }


@router.post("/interview/answer")
async def evaluate_interview_answer(payload: InterviewAnswerIn) -> dict[str, Any]:
    words = len(payload.answer.split())
    lower = payload.answer.lower()
    tips: list[str] = []
    score = 55

    if words >= 18:
        score += 18
    else:
        tips.append("Aim for 2–4 clear sentences (about 25–60 words) with one concrete example.")
    if any(k in lower for k in ("app", "verify", "check", "soundbox", "bank", "sheet", "source", "customer", "result", "helped")):
        score += 15
    else:
        tips.append("Mention a specific action or tool you used (e.g., checking inside the bank app or tracking in a sheet).")
    if any(ch.isdigit() for ch in payload.answer):
        score += 10
    else:
        tips.append("Add a simple number if possible (e.g., 'saved 20 minutes daily' or 'handled 15 orders').")

    score = min(98, score)
    return {
        "score": score,
        "strength": "Clear, respectful communication focused on solving a real problem." if score >= 75 else "Good start — keep practicing aloud with one real-life example.",
        "tips": tips or ["Strong answer! Practice speaking it calmly in under 60 seconds."],
        "model_version": "interview-coach-rubric-v1",
    }
