"""Health & logging PII redaction smoke tests."""

from fastapi.testclient import TestClient

from app.core.logging import redact_pii
from app.main import app


def test_health_endpoint() -> None:
    client = TestClient(app)
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers["x-frame-options"] == "DENY"


def test_ready_endpoint() -> None:
    client = TestClient(app)
    res = client.get("/api/v1/health/ready")
    assert res.status_code == 200
    assert res.json()["status"] == "ready"


def test_pii_redaction() -> None:
    raw = "Call +91 9876543210 or mail user@example.com UPI rahul@okaxis Aadhaar 2345 6789 0123 otp=998877"
    cleaned = redact_pii(raw)
    assert "9876543210" not in cleaned
    assert "user@example.com" not in cleaned
    assert "rahul@okaxis" not in cleaned
    assert "2345 6789 0123" not in cleaned
    assert "998877" not in cleaned
