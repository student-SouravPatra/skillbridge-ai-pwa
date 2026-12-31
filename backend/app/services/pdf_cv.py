"""Pure-Python PDF CV generator using ReportLab (free, zero native system deps)."""

from __future__ import annotations

import io
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_resume_pdf(
    *,
    display_name: str,
    city: str,
    state: str,
    trade: str,
    mode: str,
    goal: str,
    languages: list[str],
    verified_skills: list[dict[str, Any]],
    resume_data: dict[str, Any],
) -> bytes:
    """Generate a clean, accessible, ATS-friendly single-page CV PDF."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=44,
        rightMargin=44,
        topMargin=42,
        bottomMargin=42,
        title=f"{display_name} — SkillBridge AI CV",
    )
    styles = getSampleStyleSheet()
    teal = colors.HexColor("#0F6A63")
    ink = colors.HexColor("#171A1C")
    muted = colors.HexColor("#505762")

    title_style = ParagraphStyle("SBTitle", parent=styles["Heading1"], textColor=teal, fontSize=20, spaceAfter=4)
    sub_style = ParagraphStyle("SBSub", parent=styles["Normal"], textColor=muted, fontSize=10, spaceAfter=14)
    h2_style = ParagraphStyle("SBH2", parent=styles["Heading2"], textColor=ink, fontSize=12, spaceBefore=12, spaceAfter=5)
    body_style = ParagraphStyle("SBBody", parent=styles["Normal"], textColor=ink, fontSize=10, leading=14)

    story: list[Any] = []
    story.append(Paragraph(display_name or "SkillBridge Learner", title_style))
    loc = ", ".join(p for p in [city, state] if p) or "India"
    story.append(
        Paragraph(
            f"{loc} &nbsp;|&nbsp; Trade: {trade.title()} &nbsp;|&nbsp; Level: {mode.title()} &nbsp;|&nbsp; Goal: {goal.replace('_', ' ').title()}",
            sub_style,
        )
    )

    summary = resume_data.get("summary") or (
        f"Motivated {trade} learner actively building AI-era digital skills on SkillBridge AI. "
        f"Languages: {', '.join(languages) or 'English'}."
    )
    story.append(Paragraph("Summary", h2_style))
    story.append(Paragraph(summary, body_style))

    experience = resume_data.get("experience", [])
    if experience:
        story.append(Paragraph("Work & Practical Experience", h2_style))
        for item in experience[:5]:
            story.append(Paragraph(f"• {item}", body_style))

    story.append(Paragraph("Verified SkillBridge AI Micro-Credentials", h2_style))
    if verified_skills:
        rows = [["Skill", "Level", "Verification Code"]]
        for cred in verified_skills:
            rows.append([
                str(cred.get("title", "")),
                str(cred.get("level", "")).title(),
                str(cred.get("code", "")),
            ])
        table = Table(rows, colWidths=[240, 90, 170])
        table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), teal),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DFD8C8")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ])
        )
        story.append(table)
    else:
        story.append(
            Paragraph("Complete lessons and quizzes on SkillBridge AI to attach tamper-evident verified credentials.", body_style)
        )

    projects = resume_data.get("projects", [])
    if projects:
        story.append(Paragraph("Practical Tasks & Projects", h2_style))
        for proj in projects[:5]:
            story.append(Paragraph(f"• {proj}", body_style))

    story.append(Spacer(1, 18))
    story.append(
        Paragraph(
            "Generated free by SkillBridge AI Career Coach. Verify listed codes at /verify/[code].",
            ParagraphStyle("SBFoot", parent=styles["Normal"], textColor=muted, fontSize=8),
        )
    )

    doc.build(story)
    return buf.getvalue()
