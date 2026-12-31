"""Idempotent database seed script for SkillBridge AI."""

from __future__ import annotations

import asyncio
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings import get_embedding_provider
from app.ai.rag import index_lesson_chunks
from app.core.config import get_settings
from app.core.security import hash_password
from app.db.base import Base, utcnow
from app.db.seed_data import EMPLOYERS_DATA, JOBS_DATA, LANGUAGES_DATA, SKILLS_DATA
from app.db.session import get_engine, get_session_factory
from app.models.entities import (
    ConsentRecord,
    Credential,
    Employer,
    Group,
    GroupMembership,
    Job,
    Language,
    Lesson,
    LessonPack,
    MasteryState,
    Passport,
    Profile,
    Quiz,
    Skill,
    SkillGraph,
    Stipend,
    User,
)
from app.services.passport import (
    build_credential_payload,
    generate_verification_code,
    sign_credential_payload,
)

logger = logging.getLogger("skillbridge.seed")


async def _ensure_user(
    db: AsyncSession,
    *,
    email: str,
    phone: str | None,
    role: str,
    display_name: str,
    lang: str,
    mode: str,
    city: str,
    state: str,
    trade: str,
    password: str,
) -> User:
    res = await db.execute(select(User).where(User.email == email))
    user = res.scalar_one_or_none()
    if user:
        return user
    user = User(
        email=email,
        phone_e164=phone,
        password_hash=hash_password(password),
        role=role,
        is_active=True,
    )
    db.add(user)
    await db.flush()
    db.add(
        Profile(
            user_id=user.id,
            display_name=display_name,
            preferred_language=lang,
            current_mode=mode,
            city=city,
            state=state,
            trade=trade,
            onboarding_completed=True,
            streak_days=4 if role == "learner" else 0,
            last_active_date=utcnow().date().isoformat(),
        )
    )
    db.add(
        ConsentRecord(
            user_id=user.id,
            consent_type="privacy",
            granted=True,
            policy_version="2026.1",
        )
    )
    db.add(
        Passport(
            user_id=user.id,
            public_slug=f"{display_name.lower().replace(' ', '-')}-{user.id[:6]}",
            share_enabled=True,
        )
    )
    await db.flush()
    return user


async def seed_database() -> None:
    settings = get_settings()
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = get_session_factory()
    embedder = get_embedding_provider()

    async with factory() as db:
        # 1. Languages
        for lang in LANGUAGES_DATA:
            existing = await db.get(Language, lang["code"])
            if not existing:
                db.add(Language(**lang))
        await db.flush()

        # 2. Demo role accounts (only when SEED_DEMO_DATA=true)
        demo_pw = settings.demo_user_password
        learner = await _ensure_user(
            db, email="learner@skillbridge.org", phone="+919000000001",
            role="learner", display_name="Asha Kulkarni", lang="en",
            mode="beginner", city="Pune", state="Maharashtra", trade="shopkeeper", password=demo_pw,
        )
        mentor = await _ensure_user(
            db, email="mentor@skillbridge.org", phone="+919000000002",
            role="mentor", display_name="Ravi Nair", lang="en",
            mode="pro", city="Bengaluru", state="Karnataka", trade="mentor", password=demo_pw,
        )
        ngo_admin = await _ensure_user(
            db, email="ngo@skillbridge.org", phone="+919000000003",
            role="ngo_admin", display_name="Meera Deshmukh", lang="hi",
            mode="intermediate", city="Pune", state="Maharashtra", trade="ngo", password=demo_pw,
        )
        admin = await _ensure_user(
            db, email="admin@skillbridge.org", phone="+919000000004",
            role="admin", display_name="SkillBridge Admin", lang="en",
            mode="pro", city="Bengaluru", state="Karnataka", trade="admin", password=demo_pw,
        )

        # 3. Skills, Packs, Lessons, Quizzes, RAG Chunks
        skill_by_slug: dict[str, Skill] = {}
        for sk in SKILLS_DATA:
            res = await db.execute(select(Skill).where(Skill.slug == sk["slug"]))
            skill = res.scalar_one_or_none()
            if not skill:
                skill = Skill(
                    slug=sk["slug"],
                    mode=sk["mode"],
                    domain=sk["domain"],
                    title_i18n=sk["title_i18n"],
                    description_i18n=sk["description_i18n"],
                    icon=sk["icon"],
                    estimated_hours=sk["estimated_hours"],
                    order_index=sk["order_index"],
                )
                db.add(skill)
                await db.flush()
            skill_by_slug[sk["slug"]] = skill

            pack_slug = f"pack-{sk['slug']}-core"
            pres = await db.execute(select(LessonPack).where(LessonPack.slug == pack_slug))
            pack = pres.scalar_one_or_none()
            if not pack:
                pack = LessonPack(
                    slug=pack_slug,
                    skill_id=skill.id,
                    language_code="en",
                    title_i18n=sk["title_i18n"],
                    version=1,
                    size_bytes=len(sk["lessons"]) * 245000,
                    lesson_count=len(sk["lessons"]),
                    audio_format="opus",
                )
                db.add(pack)
                await db.flush()

            for idx, (l_slug, title_en, title_hi, summary_en, step_body, task_en) in enumerate(sk["lessons"], start=1):
                full_slug = f"{sk['slug']}-{l_slug}"
                lres = await db.execute(select(Lesson).where(Lesson.slug == full_slug))
                lesson = lres.scalar_one_or_none()
                if not lesson:
                    content_i18n = {
                        "en": {
                            "title": title_en,
                            "summary": summary_en,
                            "steps": [
                                f"Understand the goal: {summary_en}",
                                step_body,
                                "Review aloud or tap Listen so the key rule sticks.",
                            ],
                            "trade_examples": {
                                "shopkeeper": f"Apply '{title_en}' directly at your counter with a real customer interaction today.",
                                "tailor": f"Use '{title_en}' when recording orders, measurements, or digital payments.",
                                "farmer": f"Practice '{title_en}' before calling buyers or checking mandi rates.",
                            },
                            "practical_task": task_en,
                        },
                        "hi": {
                            "title": title_hi,
                            "summary": f"{title_hi} — {summary_en}",
                            "steps": [
                                f"लक्ष्य समझें: {title_hi}",
                                step_body,
                                "मुख्य नियम को बोलकर दोहराएं और नीचे दिया छोटा अभ्यास करें।",
                            ],
                            "trade_examples": {
                                "shopkeeper": f"अपनी दुकान पर आज '{title_hi}' का उपयोग करके अभ्यास करें।",
                                "tailor": f"ग्राहक के ऑर्डर या पेमेंट में '{title_hi}' लागू करें।",
                                "farmer": f"खरीदारों से बातचीत या भुगतान में '{title_hi}' आज़माएं।",
                            },
                            "practical_task": task_en,
                        },
                    }
                    lesson = Lesson(
                        slug=full_slug,
                        skill_id=skill.id,
                        pack_id=pack.id,
                        mode=sk["mode"],
                        order_index=idx,
                        duration_minutes=5 if sk["mode"] == "beginner" else 8,
                        content_i18n=content_i18n,
                        audio_urls={"en": f"/audio/{full_slug}-en.opus", "hi": f"/audio/{full_slug}-hi.opus"},
                        status="published",
                        author_id=admin.id,
                        reviewer_id=mentor.id,
                    )
                    db.add(lesson)
                    await db.flush()
                    await index_lesson_chunks(db, lesson, languages=["en", "hi"])

                # Lesson quiz (1 per lesson = 45 quizzes)
                qres = await db.execute(select(Quiz).where(Quiz.lesson_id == lesson.id))
                if not qres.scalar_one_or_none():
                    db.add(
                        Quiz(
                            lesson_id=lesson.id,
                            skill_id=skill.id,
                            mode=sk["mode"],
                            difficulty=1 if sk["mode"] == "beginner" else (2 if sk["mode"] == "intermediate" else 3),
                            question_i18n={
                                "en": f"For '{title_en}', what is the safest and most effective action?",
                                "hi": f"'{title_hi}' के लिए सबसे सही और सुरक्षित कदम क्या है?",
                            },
                            options_i18n={
                                "en": [
                                    step_body[:95],
                                    "Skip checking details and rush immediately",
                                    "Share your OTP/PIN with whoever asks first",
                                    "Ignore this step during real customer work",
                                ],
                                "hi": [
                                    step_body[:95],
                                    "बिना जांचे तुरंत आगे बढ़ जाएं",
                                    "जो भी माँगे उसे अपना OTP या PIN बता दें",
                                    "असली काम में इस नियम को अनदेखा करें",
                                ],
                            },
                            correct_index=0,
                            explanation_i18n={
                                "en": f"Remember: {step_body}",
                                "hi": f"याद रखें: {step_body}",
                            },
                            is_placement=False,
                        )
                    )

            # 1 adaptive placement quiz per skill (9 placement questions spanning all modes)
            pres_q = await db.execute(
                select(Quiz).where(Quiz.skill_id == skill.id, Quiz.is_placement.is_(True))
            )
            if not pres_q.scalar_one_or_none():
                placement_q = {
                    "smartphone-basics": ("How should you save mobile data on a prepaid plan?", ["Enable Data Saver & disable auto-play videos", "Install random APK cleaners", "Keep hotspot open 24/7", "Stream HD video on 3G"], 0),
                    "safe-upi-scams": ("When do you need to enter your UPI PIN?", ["Only when sending money out", "To receive a refund", "To accept lottery prize money", "When someone sends a QR photo"], 0),
                    "digital-forms-ai": ("What should you NEVER paste into a public AI chat?", ["Aadhaar number, OTP, or bank PIN", "A draft polite greeting", "A generic cooking recipe", "A request to explain a term"], 0),
                    "ai-customer-replies": ("What belongs in a clear WhatsApp order confirmation?", ["Item, quantity, total ₹, advance, pickup date", "Only 'ok'", "Your UPI PIN", "A forwarded meme"], 0),
                    "smart-bookkeeping": ("What is true net business savings?", ["Sales minus costs and personal withdrawals", "Total cash in the drawer at noon", "Only UPI money received", "Gross revenue before buying stock"], 0),
                    "trade-content-marketing": ("What gives the clearest product photo on a budget phone?", ["Natural daylight near a window & clean lens", "Dark room with harsh flash", "Heavy blurry zoom", "Cluttered background"], 0),
                    "prompt-engineering": ("Which elements make a reliable business prompt?", ["Role, Task, Context, and Output Format", "Single vague word", "Repeating 'please' 10 times", "No source or constraints"], 0),
                    "data-spreadsheets": ("Which formula sums sales matching multiple conditions?", ["SUMIFS", "CONCAT", "RAND", "NOW"], 0),
                    "web-coding-freelance": ("What is best practice when pricing a freelance website?", ["Written scope, milestones & timeline", "Start without agreement", "Skip mobile testing", "Hardcode client passwords in HTML"], 0),
                }[sk["slug"]]
                db.add(
                    Quiz(
                        lesson_id=None,
                        skill_id=skill.id,
                        mode=sk["mode"],
                        difficulty=1 if sk["mode"] == "beginner" else (2 if sk["mode"] == "intermediate" else 3),
                        question_i18n={"en": placement_q[0], "hi": placement_q[0]},
                        options_i18n={"en": placement_q[1], "hi": placement_q[1]},
                        correct_index=placement_q[2],
                        explanation_i18n={"en": f"Correct answer: {placement_q[1][0]}", "hi": f"सही उत्तर: {placement_q[1][0]}"},
                        is_placement=True,
                    )
                )

        # Prerequisite DAG edges
        for sk in SKILLS_DATA:
            target = skill_by_slug[sk["slug"]]
            for prereq_slug in sk["prereqs"]:
                pre = skill_by_slug[prereq_slug]
                existing = await db.execute(
                    select(SkillGraph).where(
                        SkillGraph.skill_id == target.id,
                        SkillGraph.prerequisite_skill_id == pre.id,
                    )
                )
                if not existing.scalar_one_or_none():
                    db.add(SkillGraph(skill_id=target.id, prerequisite_skill_id=pre.id))

        await db.flush()

        # 4. Employers & 22 local jobs
        employers: list[Employer] = []
        for idx, emp in enumerate(EMPLOYERS_DATA):
            emp_user = await _ensure_user(
                db,
                email=emp["email"],
                phone=f"+91900000010{idx}",
                role="employer",
                display_name=emp["org_name"],
                lang="en",
                mode="pro",
                city=emp["city"],
                state=emp["state"],
                trade="employer",
                password=demo_pw,
            )
            eres = await db.execute(select(Employer).where(Employer.user_id == emp_user.id))
            emp_row = eres.scalar_one_or_none()
            if not emp_row:
                emp_row = Employer(
                    user_id=emp_user.id,
                    org_name=emp["org_name"],
                    org_type=emp["org_type"],
                    city=emp["city"],
                    state=emp["state"],
                    verified=emp["verified"],
                    contact_email=emp["email"],
                    description=emp["description"],
                )
                db.add(emp_row)
                await db.flush()
            employers.append(emp_row)

        existing_jobs = (await db.execute(select(Job))).scalars().all()
        if not existing_jobs:
            for (emp_idx, title, desc, jtype, city, state, remote, pmin, pmax, period, req_slugs, langs, mode_lvl) in JOBS_DATA:
                req_ids = [skill_by_slug[s].id for s in req_slugs if s in skill_by_slug]
                db.add(
                    Job(
                        employer_id=employers[emp_idx].id,
                        title=title,
                        description=desc,
                        job_type=jtype,
                        city=city,
                        state=state,
                        remote_allowed=remote,
                        pay_min_inr=pmin,
                        pay_max_inr=pmax,
                        pay_period=period,
                        required_skill_ids=req_ids,
                        language_codes=langs,
                        mode_level=mode_lvl,
                        is_active=True,
                        embedding=embedder.embed(f"{title} {desc} {' '.join(req_slugs)}"),
                    )
                )

        # 5. Seed one verified Skill Passport credential for the demo learner so /passport & /verify shine immediately
        safe_upi_skill = skill_by_slug["safe-upi-scams"]
        ms_res = await db.execute(
            select(MasteryState).where(
                MasteryState.user_id == learner.id, MasteryState.skill_id == safe_upi_skill.id
            )
        )
        if not ms_res.scalar_one_or_none():
            db.add(
                MasteryState(
                    user_id=learner.id,
                    skill_id=safe_upi_skill.id,
                    p_known=0.88,
                    attempts_count=5,
                    correct_count=5,
                    lessons_completed=5,
                    lesson_ids_completed=[],
                    suggested_mode="intermediate",
                )
            )

        pp_res = await db.execute(select(Passport).where(Passport.user_id == learner.id))
        passport = pp_res.scalar_one_or_none()
        if passport:
            cred_res = await db.execute(
                select(Credential).where(
                    Credential.user_id == learner.id, Credential.skill_id == safe_upi_skill.id
                )
            )
            if not cred_res.scalar_one_or_none():
                code = generate_verification_code()
                issued = utcnow()
                payload = build_credential_payload(
                    verification_code=code,
                    user_id=learner.id,
                    skill_slug=safe_upi_skill.slug,
                    level="beginner",
                    mastery_score=0.88,
                    issued_at=issued,
                )
                phash, sig, kid = sign_credential_payload(payload)
                db.add(
                    Credential(
                        passport_id=passport.id,
                        user_id=learner.id,
                        skill_id=safe_upi_skill.id,
                        verification_code=code,
                        title_i18n=safe_upi_skill.title_i18n,
                        level="beginner",
                        mastery_score=0.88,
                        issued_at=issued,
                        payload_hash=phash,
                        signature=sig,
                        key_id=kid,
                        qr_payload=f"/en/verify/{code}",
                    )
                )

        # 6. Community study groups, skill-swap circle & NGO cohort
        grp_res = await db.execute(select(Group))
        if not grp_res.scalars().first():
            g1 = Group(
                name="Pune Safe UPI & Digital Basics Circle",
                description="Weekly voice-friendly Q&A for shopkeepers and first-time smartphone users.",
                skill_id=safe_upi_skill.id,
                language_code="mr",
                city="Pune",
                is_skill_swap=False,
                created_by=mentor.id,
            )
            g2 = Group(
                name="Tailors & Shopkeepers AI Swap",
                description="Peer-to-peer skill swap: trade bookkeeping tips for WhatsApp catalog ideas.",
                skill_id=skill_by_slug["ai-customer-replies"].id,
                language_code="hi",
                city="Jaipur",
                is_skill_swap=True,
                created_by=learner.id,
            )
            g3 = Group(
                name="Sahyadri Youth Cohort 2026",
                description="Sponsored NGO cohort tracking completion and micro-stipend milestones.",
                skill_id=skill_by_slug["smart-bookkeeping"].id,
                language_code="en",
                city="Pune",
                cohort_code="NGO-PUNE-2026",
                created_by=ngo_admin.id,
            )
            db.add_all([g1, g2, g3])
            await db.flush()
            db.add_all([
                GroupMembership(group_id=g1.id, user_id=learner.id, member_role="member"),
                GroupMembership(group_id=g1.id, user_id=mentor.id, member_role="mentor"),
                GroupMembership(group_id=g3.id, user_id=learner.id, member_role="member"),
                GroupMembership(group_id=g3.id, user_id=ngo_admin.id, member_role="admin"),
                Stipend(
                    cohort_group_id=g3.id,
                    user_id=learner.id,
                    amount_inr=250,
                    milestone="Completed Safe UPI & Scam Defense",
                    upi_ref_mock="UPI-MOCK-2026-0001",
                    status="disbursed",
                ),
            ])

        await db.commit()
        logger.info("Seed completed successfully.")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(seed_database())
