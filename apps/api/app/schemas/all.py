"""Pydantic V2 request and response schemas for SkillBridge AI API."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

RoleType = Literal["learner", "mentor", "employer", "ngo_admin", "admin"]
ModeType = Literal["beginner", "intermediate", "pro"]
GoalType = Literal["get_job", "upgrade_work", "start_business"]


class OtpRequestIn(BaseModel):
    phone_e164: str = Field(..., pattern=r"^\+?[1-9]\d{9,14}$", examples=["+919876543210"])


class OtpVerifyIn(BaseModel):
    phone_e164: str = Field(..., pattern=r"^\+?[1-9]\d{9,14}$")
    code: str = Field(..., min_length=4, max_length=8)
    preferred_language: str = "en"
    is_minor: bool = False
    guardian_consent_verified: bool = False


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    display_name: str = Field(default="Learner", min_length=1, max_length=120)
    preferred_language: str = "en"
    role: Literal["learner", "mentor", "employer", "ngo_admin"] = "learner"
    is_minor: bool = False
    guardian_consent_verified: bool = False
    privacy_consent: bool = True


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class RefreshIn(BaseModel):
    refresh_token: str | None = None


class TokenOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"  # noqa: S105
    user_id: str
    role: str
    display_name: str
    preferred_language: str
    current_mode: str
    onboarding_completed: bool


class ProfilePatchIn(BaseModel):
    display_name: str | None = Field(default=None, max_length=120)
    preferred_language: str | None = None
    current_mode: ModeType | None = None
    goal: GoalType | None = None
    trade: str | None = Field(default=None, max_length=80)
    city: str | None = Field(default=None, max_length=80)
    state: str | None = Field(default=None, max_length=80)
    pincode: str | None = Field(default=None, max_length=10)
    low_data_mode: bool | None = None
    font_scale: float | None = Field(default=None, ge=0.85, le=1.5)
    dyslexia_font: bool | None = None
    high_contrast: bool | None = None
    store_voice_opt_in: bool | None = None
    weekly_goal_minutes: int | None = Field(default=None, ge=10, le=600)
    quiet_hours_start: int | None = Field(default=None, ge=0, le=23)
    quiet_hours_end: int | None = Field(default=None, ge=0, le=23)


class OnboardingIn(BaseModel):
    preferred_language: str = "en"
    display_name: str = Field(default="Learner", max_length=120)
    goal: GoalType = "get_job"
    trade: str = "general"
    city: str = ""
    state: str = ""
    current_mode: ModeType = "beginner"
    privacy_consent: bool = True
    voice_storage_opt_in: bool = False
    is_minor: bool = False
    guardian_consent_verified: bool = False


class ConsentIn(BaseModel):
    consent_type: Literal[
        "terms", "privacy", "data_processing", "voice_storage",
        "guardian", "notifications", "cohort_share",
    ]
    granted: bool
    policy_version: str = "2026.1"


class QuizAttemptIn(BaseModel):
    quiz_id: str | None = None
    lesson_id: str | None = None
    skill_id: str
    client_id: str = Field(..., min_length=4, max_length=64)
    selected_index: int = Field(..., ge=0, le=10)
    response_ms: int = Field(default=0, ge=0)
    mode_at_attempt: ModeType = "beginner"
    completed_task: bool = False


class PlacementSubmitIn(BaseModel):
    answers: list[dict[str, Any]]  # [{"quiz_id": "...", "selected_index": 0}]


class ModeOverrideIn(BaseModel):
    mode: ModeType


class TutorChatIn(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    language: str = "en"
    trade: str = "general"
    mode: ModeType = "beginner"


class ScamCheckIn(BaseModel):
    message: str = Field(..., min_length=3, max_length=3000)


class SyncPushIn(BaseModel):
    attempts: list[QuizAttemptIn] = Field(default_factory=list)
    completed_lesson_ids: list[str] = Field(default_factory=list)
    profile_fields: dict[str, dict[str, Any]] = Field(default_factory=dict)


class CredentialAppealIn(BaseModel):
    note: str = Field(..., min_length=5, max_length=1000)


class PassportShareIn(BaseModel):
    share_enabled: bool


class JobApplyIn(BaseModel):
    cover_note: str = Field(default="", max_length=1000)


class JobAppealIn(BaseModel):
    reason: str = Field(..., min_length=5, max_length=1000)


class EmployerProfileIn(BaseModel):
    org_name: str = Field(..., min_length=2, max_length=160)
    org_type: str = "small_business"
    city: str = Field(..., min_length=2, max_length=80)
    state: str = Field(..., min_length=2, max_length=80)
    description: str = ""


class JobCreateIn(BaseModel):
    title: str = Field(..., min_length=3, max_length=160)
    description: str = Field(..., min_length=10, max_length=4000)
    job_type: Literal["gig", "apprenticeship", "full_time", "part_time", "freelance"] = "gig"
    city: str = Field(..., min_length=2, max_length=80)
    state: str = Field(..., min_length=2, max_length=80)
    remote_allowed: bool = False
    pay_min_inr: int = Field(default=0, ge=0)
    pay_max_inr: int = Field(default=0, ge=0)
    pay_period: str = "month"
    required_skill_ids: list[str] = Field(default_factory=list)
    language_codes: list[str] = Field(default_factory=lambda: ["en"])
    mode_level: ModeType = "beginner"


class ApplicationStatusIn(BaseModel):
    status: Literal["applied", "shortlisted", "interview", "accepted", "rejected"]


class MessageIn(BaseModel):
    body: str = Field(..., min_length=1, max_length=2000)
    recipient_id: str | None = None


class GroupCreateIn(BaseModel):
    name: str = Field(..., min_length=3, max_length=120)
    description: str = ""
    skill_id: str | None = None
    language_code: str = "en"
    city: str = ""
    is_skill_swap: bool = False


class ReportIn(BaseModel):
    target_type: Literal["message", "user", "job", "credential", "lesson"]
    target_id: str
    reason: str = Field(..., min_length=4, max_length=1000)


class BlockIn(BaseModel):
    blocked_id: str


class CohortCreateIn(BaseModel):
    name: str = Field(..., min_length=3, max_length=120)
    description: str = ""
    cohort_code: str = Field(..., min_length=3, max_length=40)
    city: str = ""
    language_code: str = "en"


class BulkOnboardIn(BaseModel):
    learners: list[dict[str, str]]  # [{"name": "...", "phone": "...", "city": "..."}]


class StipendCreateIn(BaseModel):
    cohort_group_id: str
    user_id: str
    amount_inr: int = Field(..., ge=50, le=10000)
    milestone: str = Field(..., min_length=3, max_length=120)


class AdminLessonCreateIn(BaseModel):
    slug: str = Field(..., min_length=3, max_length=120)
    skill_id: str
    mode: ModeType = "beginner"
    order_index: int = 1
    duration_minutes: int = 6
    title_en: str
    summary_en: str
    steps_en: list[str]
    practical_task_en: str
    ai_drafted: bool = False


class AdminAIDraftIn(BaseModel):
    topic: str = Field(..., min_length=3, max_length=200)
    mode: ModeType = "beginner"
    language: str = "en"
    trade: str = "general"


class ReportResolveIn(BaseModel):
    status: Literal["reviewed", "resolved", "dismissed"]
    moderator_note: str = ""


class CareerResumeTurnIn(BaseModel):
    summary: str = ""
    experience_item: str = ""
    project_item: str = ""


class InterviewStartIn(BaseModel):
    role_title: str = "Digital Support Associate"
    mode: ModeType = "beginner"


class InterviewAnswerIn(BaseModel):
    question: str
    answer: str = Field(..., min_length=3, max_length=2000)


class PaginatedOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    items: list[Any]
    total: int
    page: int
    page_size: int
    total_pages: int


class TimestampedOut(BaseModel):
    id: str
    created_at: datetime | None = None
