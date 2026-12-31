"""Application settings loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed configuration with safe dev defaults and production guardrails."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: str = "development"
    app_name: str = "SkillBridge AI"
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"
    enable_otel: bool = False
    otel_exporter_otlp_endpoint: str = ""

    jwt_secret_key: str = "dev-only-jwt-secret-change-in-production-32bytes"  # noqa: S105
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 14
    passport_signing_secret: str = "dev-only-passport-secret-change-in-prod-32b"  # noqa: S105
    passport_key_id: str = "sb-hmac-v1"

    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    database_url: str = "sqlite+aiosqlite:///./skillbridge_dev.db"
    database_sync_url: str = "sqlite:///./skillbridge_dev.db"
    redis_url: str = ""
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    otp_provider: str = "mock"
    otp_static_dev_code: str = "123456"
    sms_provider: str = "mock"

    seed_demo_data: bool = True
    demo_user_password: str = "SkillBridge@Dev2026"  # noqa: S105

    llm_provider: str = "grounded_local"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:3b"
    enable_hosted_llm: bool = False
    hosted_llm_base_url: str = ""
    hosted_llm_api_key: str = ""
    hosted_llm_model: str = ""

    embedding_provider: str = "local_multilingual_hash"
    embedding_model_name: str = "intfloat/multilingual-e5-small"
    rag_min_similarity: float = 0.14

    stt_provider: str = "mock_ephemeral"
    whisper_model_size: str = "tiny"
    tts_provider: str = "mock_ephemeral"
    piper_voice_path: str = ""

    rate_limit_enabled: bool = True
    rate_limit_auth_per_min: int = 20
    rate_limit_tutor_per_min: int = 30
    rate_limit_default_per_min: int = 120

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @field_validator("app_env")
    @classmethod
    def _normalize_env(cls, value: str) -> str:
        return value.strip().lower()

    @model_validator(mode="after")
    def _check_production_secrets(self) -> Settings:
        if self.app_env == "production":
            if "dev-only" in self.jwt_secret_key or "CHANGE_ME" in self.jwt_secret_key or len(self.jwt_secret_key) < 32:
                raise ValueError("JWT_SECRET_KEY must be a strong >=32 char secret in production")
            if "dev-only" in self.passport_signing_secret or "CHANGE_ME" in self.passport_signing_secret or len(self.passport_signing_secret) < 32:
                raise ValueError("PASSPORT_SIGNING_SECRET must be a strong >=32 char secret in production")
            if self.otp_provider == "mock":
                raise ValueError("OTP_PROVIDER cannot be 'mock' in production")
        return self


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
