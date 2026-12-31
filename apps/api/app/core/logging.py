"""Structured JSON logging with automatic PII redaction and OTel-ready fields."""

from __future__ import annotations

import json
import logging
import re
from datetime import UTC, datetime
from typing import Any

# Regex patterns for Indian & universal PII redaction in logs
_PII_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
    (re.compile(r"(?:\+?91[\s-]?)?[6-9]\d{9}\b"), "[REDACTED_PHONE]"),
    (re.compile(r"\b[2-9]\d{3}[\s-]?\d{4}[\s-]?\d{4}\b"), "[REDACTED_AADHAAR]"),
    (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "[REDACTED_PAN]"),
    (re.compile(r"\b[\w.\-]{2,}@(?:upi|ybl|oksbi|okhdfcbank|okaxis|okicici|paytm|ibl|axl)\b", re.I), "[REDACTED_UPI]"),
    (re.compile(r"(?i)(otp|pin|password|token|secret|bearer)\s*[:=]\s*['\"]?[^\s,'\";}]+"), r"\1=[REDACTED]"),
]


def redact_pii(text: str) -> str:
    """Redact common PII patterns from a string before logging or auditing."""
    if not text:
        return text
    redacted = text
    for pattern, replacement in _PII_PATTERNS:
        redacted = pattern.sub(replacement, redacted)
    return redacted


def redact_obj(value: Any) -> Any:
    """Recursively redact PII inside dicts, lists, and strings."""
    if isinstance(value, str):
        return redact_pii(value)
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        sensitive_keys = {"password", "password_hash", "token", "access_token", "refresh_token", "otp", "secret", "authorization"}
        for k, v in value.items():
            if str(k).lower() in sensitive_keys:
                out[k] = "[REDACTED]"
            else:
                out[k] = redact_obj(v)
        return out
    if isinstance(value, list):
        return [redact_obj(item) for item in value]
    return value


class JsonPiiRedactingFormatter(logging.Formatter):
    """Emit structured JSON log lines with trace/request IDs and redacted messages."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": redact_pii(record.getMessage()),
        }
        for attr in ("request_id", "trace_id", "span_id", "method", "path", "status_code", "duration_ms"):
            val = getattr(record, attr, None)
            if val is not None:
                payload[attr] = val
        if record.exc_info:
            payload["exception"] = redact_pii(self.formatException(record.exc_info))
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(level: str = "INFO") -> None:
    """Configure root logger once with JSON PII-redacting formatter."""
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    handler = logging.StreamHandler()
    handler.setFormatter(JsonPiiRedactingFormatter())
    root.handlers = [handler]
