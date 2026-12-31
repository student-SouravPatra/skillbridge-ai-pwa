"""Complete relational + vector schema for SkillBridge AI (20+ core tables)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPKMixin, utcnow
from app.models.types import EmbeddingVector


class Language(Base):
    """Config-driven language registry."""

    __tablename__ = "languages"

    code: Mapped[str] = mapped_column(String(10), primary_key=True)
    name_en: Mapped[str] = mapped_column(String(64), nullable=False)
    native_name: Mapped[str] = mapped_column(String(64), nullable=False)
    script: Mapped[str] = mapped_column(String(32), default="Latin", nullable=False)
    rtl: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    tts_voice: Mapped[str] = mapped_column(String(64), default="en-IN", nullable=False)
    whisper_lang: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class User(Base, UUIDPKMixin, TimestampMixin):
    """Core user account supporting phone OTP and email auth with RBAC."""

    __tablename__ = "users"

    email: Mapped[str | None] = mapped_column(String(255), unique=True, index=True, nullable=True)
    phone_e164: Mapped[str | None] = mapped_column(String(20), unique=True, index=True, nullable=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    role: Mapped[str] = mapped_column(String(24), default="learner", index=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_minor: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    guardian_consent_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    refresh_token_jti: Mapped[str | None] = mapped_column(String(64), nullable=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    profile: Mapped[Profile | None] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    passport: Mapped[Passport | None] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )


class Profile(Base, TimestampMixin):
    """Learner/user preferences, accessibility flags, streak, resume, and sync version map."""

    __tablename__ = "profiles"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    display_name: Mapped[str] = mapped_column(String(120), default="Learner", nullable=False)
    preferred_language: Mapped[str] = mapped_column(
        String(10), ForeignKey("languages.code"), default="en", nullable=False
    )
    current_mode: Mapped[str] = mapped_column(String(20), default="beginner", index=True, nullable=False)
    goal: Mapped[str] = mapped_column(String(32), default="get_job", nullable=False)
    trade: Mapped[str] = mapped_column(String(80), default="general", nullable=False)
    city: Mapped[str] = mapped_column(String(80), default="", index=True, nullable=False)
    state: Mapped[str] = mapped_column(String(80), default="", index=True, nullable=False)
    pincode: Mapped[str] = mapped_column(String(10), default="", nullable=False)
    # Optional demographic fields strictly excluded from matching features; used only for bias audits
    gender_optional: Mapped[str | None] = mapped_column(String(32), nullable=True)
    education_optional: Mapped[str | None] = mapped_column(String(64), nullable=True)

    low_data_mode: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    font_scale: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    dyslexia_font: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    high_contrast: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    store_voice_opt_in: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    quiet_hours_start: Mapped[int] = mapped_column(Integer, default=21, nullable=False)
    quiet_hours_end: Mapped[int] = mapped_column(Integer, default=8, nullable=False)

    weekly_goal_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    streak_days: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    grace_days_remaining: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    last_active_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    onboarding_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    resume_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    version_map: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    user: Mapped[User] = relationship(back_populates="profile")


class Skill(Base, UUIDPKMixin, TimestampMixin):
    """Skill node belonging to a learning mode (beginner/intermediate/pro)."""

    __tablename__ = "skills"

    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    mode: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    domain: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    title_i18n: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False)
    description_i18n: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False)
    icon: Mapped[str] = mapped_column(String(40), default="book", nullable=False)
    estimated_hours: Mapped[float] = mapped_column(Float, default=2.0, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class SkillGraph(Base):
    """Prerequisite directed acyclic graph between skills."""

    __tablename__ = "skill_graph"

    skill_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True
    )
    prerequisite_skill_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True
    )


class LessonPack(Base, UUIDPKMixin, TimestampMixin):
    """Downloadable offline lesson pack bundle with explicit byte size & audio format."""

    __tablename__ = "lesson_packs"

    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    skill_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("skills.id", ondelete="CASCADE"), index=True, nullable=False
    )
    language_code: Mapped[str] = mapped_column(
        String(10), ForeignKey("languages.code"), default="en", nullable=False
    )
    title_i18n: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    lesson_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    audio_format: Mapped[str] = mapped_column(String(16), default="opus", nullable=False)


class Lesson(Base, UUIDPKMixin, TimestampMixin):
    """Modular lesson containing localized text, steps, trade examples, task, and audio refs."""

    __tablename__ = "lessons"

    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    skill_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("skills.id", ondelete="CASCADE"), index=True, nullable=False
    )
    pack_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("lesson_packs.id", ondelete="SET NULL"), nullable=True
    )
    mode: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=6, nullable=False)
    content_i18n: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    audio_urls: Mapped[dict[str, str]] = mapped_column(JSON, default=dict, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="published", index=True, nullable=False)
    ai_drafted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    author_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewer_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    __table_args__ = (Index("ix_lessons_skill_order", "skill_id", "order_index"),)


class LessonChunk(Base, UUIDPKMixin, TimestampMixin):
    """RAG retrieval chunk with 384-dim embedding (pgvector on Postgres, JSON on SQLite)."""

    __tablename__ = "lesson_chunks"

    lesson_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("lessons.id", ondelete="CASCADE"), index=True, nullable=False
    )
    language_code: Mapped[str] = mapped_column(String(10), index=True, default="en", nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    embedding: Mapped[list[float] | None] = mapped_column(EmbeddingVector(384), nullable=True)


class Quiz(Base, UUIDPKMixin, TimestampMixin):
    """Lesson quiz and adaptive placement question bank."""

    __tablename__ = "quizzes"

    lesson_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("lessons.id", ondelete="CASCADE"), index=True, nullable=True
    )
    skill_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("skills.id", ondelete="CASCADE"), index=True, nullable=False
    )
    mode: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    difficulty: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    question_i18n: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False)
    options_i18n: Mapped[dict[str, list[str]]] = mapped_column(JSON, nullable=False)
    correct_index: Mapped[int] = mapped_column(Integer, nullable=False)
    explanation_i18n: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False)
    is_placement: Mapped[bool] = mapped_column(Boolean, default=False, index=True, nullable=False)


class QuizAttempt(Base, UUIDPKMixin):
    """Idempotent quiz attempt log with SM-2 spaced repetition scheduling fields."""

    __tablename__ = "attempts"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    quiz_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("quizzes.id", ondelete="SET NULL"), nullable=True
    )
    lesson_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("lessons.id", ondelete="SET NULL"), nullable=True
    )
    skill_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("skills.id", ondelete="CASCADE"), index=True, nullable=False
    )
    client_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    selected_index: Mapped[int] = mapped_column(Integer, default=-1, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    response_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    mode_at_attempt: Mapped[str] = mapped_column(String(20), default="beginner", nullable=False)
    completed_task: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ease_factor: Mapped[float] = mapped_column(Float, default=2.5, nullable=False)
    interval_days: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    next_review_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), index=True, nullable=True
    )
    attempted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    synced_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class MasteryState(Base):
    """Per-user per-skill Bayesian Knowledge Tracing (BKT) mastery state."""

    __tablename__ = "mastery_states"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    skill_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True
    )
    p_known: Mapped[float] = mapped_column(Float, default=0.2, nullable=False)
    p_learn: Mapped[float] = mapped_column(Float, default=0.18, nullable=False)
    p_guess: Mapped[float] = mapped_column(Float, default=0.25, nullable=False)
    p_slip: Mapped[float] = mapped_column(Float, default=0.10, nullable=False)
    attempts_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    correct_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    lessons_completed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    lesson_ids_completed: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    suggested_mode: Mapped[str | None] = mapped_column(String(20), nullable=True)
    last_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class Passport(Base, UUIDPKMixin, TimestampMixin):
    """User's shareable Skill Passport container."""

    __tablename__ = "passports"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    public_slug: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    share_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    verification_key_id: Mapped[str] = mapped_column(String(32), default="sb-hmac-v1", nullable=False)
    summary_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    user: Mapped[User] = relationship(back_populates="passport")
    credentials: Mapped[list[Credential]] = relationship(
        back_populates="passport", cascade="all, delete-orphan"
    )


class Credential(Base, UUIDPKMixin, TimestampMixin):
    """Tamper-evident micro-credential with SHA-256 hash, signature, and QR payload."""

    __tablename__ = "credentials"

    passport_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("passports.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    skill_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("skills.id", ondelete="CASCADE"), index=True, nullable=False
    )
    verification_code: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    title_i18n: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False)
    level: Mapped[str] = mapped_column(String(20), nullable=False)
    mastery_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    payload_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    signature: Mapped[str] = mapped_column(String(128), nullable=False)
    key_id: Mapped[str] = mapped_column(String(32), default="sb-hmac-v1", nullable=False)
    qr_payload: Mapped[str] = mapped_column(String(255), nullable=False)
    appeal_status: Mapped[str] = mapped_column(String(20), default="none", nullable=False)
    appeal_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    passport: Mapped[Passport] = relationship(back_populates="credentials")

    __table_args__ = (UniqueConstraint("user_id", "skill_id", name="uq_credential_user_skill"),)


class Employer(Base, UUIDPKMixin, TimestampMixin):
    """Local business, cooperative, or employer profile."""

    __tablename__ = "employers"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    org_name: Mapped[str] = mapped_column(String(160), nullable=False)
    org_type: Mapped[str] = mapped_column(String(64), default="small_business", nullable=False)
    city: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    state: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    contact_email: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)


class Job(Base, UUIDPKMixin, TimestampMixin):
    """Local gig, apprenticeship, freelance, or full-time opportunity."""

    __tablename__ = "jobs"

    employer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("employers.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    job_type: Mapped[str] = mapped_column(String(32), default="gig", index=True, nullable=False)
    city: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    state: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    remote_allowed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    pay_min_inr: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    pay_max_inr: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    pay_period: Mapped[str] = mapped_column(String(20), default="month", nullable=False)
    required_skill_ids: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    language_codes: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    mode_level: Mapped[str] = mapped_column(String(20), default="beginner", index=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)
    embedding: Mapped[list[float] | None] = mapped_column(EmbeddingVector(384), nullable=True)


class Application(Base, UUIDPKMixin, TimestampMixin):
    """Learner application to a job with stored match explanation and appeal path."""

    __tablename__ = "applications"

    job_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("jobs.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(String(24), default="applied", index=True, nullable=False)
    match_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    cover_note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    appeal_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (UniqueConstraint("job_id", "user_id", name="uq_application_job_user"),)


class Group(Base, UUIDPKMixin, TimestampMixin):
    """Community study group, skill-swap circle, or NGO cohort."""

    __tablename__ = "groups"

    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    skill_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("skills.id", ondelete="SET NULL"), nullable=True
    )
    language_code: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    city: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    is_skill_swap: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    cohort_code: Mapped[str | None] = mapped_column(String(40), unique=True, index=True, nullable=True)
    created_by: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )


class GroupMembership(Base):
    """Membership join table between users and groups/NGO cohorts."""

    __tablename__ = "group_memberships"

    group_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("groups.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    member_role: Mapped[str] = mapped_column(String(20), default="member", nullable=False)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Message(Base, UUIDPKMixin):
    """Group Q&A messages and direct employer-candidate messages."""

    __tablename__ = "messages"

    group_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("groups.id", ondelete="CASCADE"), index=True, nullable=True
    )
    sender_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    recipient_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=True
    )
    body: Mapped[str] = mapped_column(Text, nullable=False)
    is_flagged: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_blocked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class UserBlock(Base):
    """User-level block list for community safety."""

    __tablename__ = "user_blocks"

    blocker_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    blocked_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Report(Base, UUIDPKMixin, TimestampMixin):
    """Moderation report for messages, jobs, credentials, users, or lessons."""

    __tablename__ = "reports"

    reporter_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    target_type: Mapped[str] = mapped_column(String(24), index=True, nullable=False)
    target_id: Mapped[str] = mapped_column(String(64), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="open", index=True, nullable=False)
    moderator_note: Mapped[str | None] = mapped_column(Text, nullable=True)


class AuditLog(Base, UUIDPKMixin):
    """PII-redacted security & AI model-version audit log."""

    __tablename__ = "audit_logs"

    actor_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True
    )
    action: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    resource_type: Mapped[str] = mapped_column(String(40), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    model_version: Mapped[str | None] = mapped_column(String(80), nullable=True)
    metadata_redacted: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    ip_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True, nullable=False
    )


class ConsentRecord(Base, UUIDPKMixin):
    """DPDP Act (India) granular consent ledger."""

    __tablename__ = "consent_records"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    consent_type: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    granted: Mapped[bool] = mapped_column(Boolean, nullable=False)
    policy_version: Mapped[str] = mapped_column(String(16), default="2026.1", nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Stipend(Base, UUIDPKMixin, TimestampMixin):
    """P2 mock UPI stipend ledger for sponsored NGO cohorts."""

    __tablename__ = "stipends"

    cohort_group_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("groups.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    amount_inr: Mapped[int] = mapped_column(Integer, nullable=False)
    milestone: Mapped[str] = mapped_column(String(120), nullable=False)
    upi_ref_mock: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="disbursed", nullable=False)


class Notification(Base, UUIDPKMixin):
    """Web push / mock SMS notification record respecting quiet hours."""

    __tablename__ = "notifications"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    channel: Mapped[str] = mapped_column(String(20), default="in_app", nullable=False)
    title: Mapped[str] = mapped_column(String(140), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    scheduled_for: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
