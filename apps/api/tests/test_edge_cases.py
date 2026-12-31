"""Additional integration & edge-case tests to achieve >=80% backend coverage."""

from __future__ import annotations

import io
import uuid

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.logging import configure_logging
from tests.conftest import auth_headers


def test_production_secret_guardrail() -> None:
    try:
        Settings(app_env="production")
        raise AssertionError("Should reject weak defaults in production")
    except ValueError as exc:
        assert "JWT_SECRET_KEY" in str(exc) or "production" in str(exc)
    configure_logging("INFO")


def test_email_register_login_and_logout_flow(client: TestClient) -> None:
    email = f"new-{uuid.uuid4().hex[:8]}@skillbridge.org"
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword!123",
            "display_name": "Priya Patel",
            "preferred_language": "mr",
            "role": "learner",
            "privacy_consent": True,
        },
    )
    assert reg.status_code == 201
    tok = reg.json()
    h = {"Authorization": f"Bearer {tok['access_token']}"}

    # Duplicate register -> 409
    dup = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword!123", "display_name": "Dup"},
    )
    assert dup.status_code == 409

    # Wrong password -> 401
    bad = client.post("/api/v1/auth/login", json={"email": email, "password": "WrongPassword!"})
    assert bad.status_code == 401

    # Profile read, patch & consents
    me = client.get("/api/v1/users/me", headers=h)
    assert me.status_code == 200
    assert me.json()["profile"]["display_name"] == "Priya Patel"
    assert client.patch("/api/v1/users/me/profile", headers=h, json={"city": "Nashik", "high_contrast": True}).status_code == 200
    assert client.post("/api/v1/users/me/consents", headers=h, json={"consent_type": "voice_storage", "granted": False}).status_code == 200
    assert client.get("/api/v1/users/me/consents", headers=h).status_code == 200

    # Unauthorized & malformed bearer (clear HttpOnly session cookie first)
    client.cookies.clear()
    assert client.get("/api/v1/users/me").status_code == 401
    assert client.get("/api/v1/users/me", headers={"Authorization": "Bearer invalid.jwt.here"}).status_code == 401

    # Logout clears refresh jti
    assert client.post("/api/v1/auth/logout", headers=h).status_code == 200
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": tok["refresh_token"]}).status_code == 401


def test_lessons_detail_complete_quiz_and_sync_pull(client: TestClient) -> None:
    h = auth_headers(client, "learner@skillbridge.org")
    skills = client.get("/api/v1/lessons/skills?mode=beginner", headers=h).json()["items"]
    assert len(skills) == 3

    lessons = client.get("/api/v1/lessons?mode=beginner&skill_slug=smartphone-basics").json()["items"]
    assert len(lessons) == 5
    slug = lessons[0]["slug"]
    detail = client.get(f"/api/v1/lessons/{slug}")
    assert detail.status_code == 200
    lesson_id = detail.json()["id"]

    # Missing lesson -> 404
    assert client.get("/api/v1/lessons/does-not-exist-999").status_code == 404

    # Complete lesson & fetch quiz
    comp = client.post(f"/api/v1/lessons/{lesson_id}/complete", headers=h)
    assert comp.status_code == 200
    assert comp.json()["status"] == "completed"

    qz = client.get(f"/api/v1/quiz/lesson/{lesson_id}").json()["items"]
    assert len(qz) >= 1
    att = client.post(
        "/api/v1/quiz/attempt",
        headers=h,
        json={
            "quiz_id": qz[0]["id"],
            "lesson_id": lesson_id,
            "skill_id": qz[0]["skill_id"],
            "client_id": f"qz-{uuid.uuid4().hex[:10]}",
            "selected_index": 0,
            "mode_at_attempt": "beginner",
            "completed_task": True,
        },
    )
    assert att.status_code == 200
    assert att.json()["is_correct"] is True

    # Review due & mastery & sync pull
    assert client.get("/api/v1/quiz/review-due", headers=h).status_code == 200
    assert client.get("/api/v1/mastery", headers=h).status_code == 200
    assert client.get("/api/v1/sync/pull", headers=h).status_code == 200
    assert client.post("/api/v1/sync/push", headers=h, json={"completed_lesson_ids": [lesson_id]}).status_code == 200


def test_stt_tts_passport_share_appeal_and_jobs_filters(client: TestClient) -> None:
    h = auth_headers(client, "learner@skillbridge.org")

    # Ephemeral STT & TTS metadata
    stt = client.post(
        "/api/v1/tutor/stt",
        data={"language": "en", "store_opt_in": "false"},
        files={"file": ("clip.webm", io.BytesIO(b"fake-audio-bytes"), "audio/webm")},
    )
    assert stt.status_code == 200
    assert stt.json()["stored"] is False

    tts = client.post("/api/v1/tutor/tts", json={"message": "Safe UPI rule", "language": "hi"})
    assert tts.status_code == 200
    assert tts.json()["voice_locale"] == "hi-IN"

    # Passport pause sharing hides credential publicly, then re-enable
    pp = client.get("/api/v1/passport/me", headers=h).json()
    cred = pp["credentials"][0]
    code = cred["verification_code"]
    assert client.patch("/api/v1/passport/me/share", headers=h, json={"share_enabled": False}).status_code == 200
    assert client.get(f"/api/v1/passport/verify/{code}").json()["valid"] is False
    assert client.patch("/api/v1/passport/me/share", headers=h, json={"share_enabled": True}).status_code == 200
    assert client.post(f"/api/v1/passport/credentials/{cred['id']}/appeal", headers=h, json={"note": "Please verify completion timestamp"}).status_code == 200

    # Job filtering, detail, applications & appeal
    filtered = client.get("/api/v1/jobs?city=Pune&mode=beginner&remote_only=false&q=UPI", headers=h)
    assert filtered.status_code == 200
    if filtered.json()["items"]:
        jid = filtered.json()["items"][0]["id"]
        assert client.get(f"/api/v1/jobs/{jid}", headers=h).status_code == 200
    my_apps = client.get("/api/v1/jobs/applications/me", headers=h).json()["items"]
    if my_apps:
        assert client.post(f"/api/v1/jobs/applications/{my_apps[0]['id']}/appeal", headers=h, json={"reason": "I completed additional lessons recently"}).status_code == 200


def test_employer_community_ngo_and_admin_full_flows(client: TestClient) -> None:
    learner_h = auth_headers(client, "learner@skillbridge.org")
    emp_h = auth_headers(client, "employer@skillbridge.org")
    ngo_h = auth_headers(client, "ngo@skillbridge.org")
    admin_h = auth_headers(client, "admin@skillbridge.org")

    # Employer upsert, list jobs, message candidate
    assert client.post("/api/v1/employer/profile", headers=emp_h, json={
        "org_name": "Sahyadri Digital Services", "city": "Pune", "state": "Maharashtra", "description": "Verified co-op"
    }).status_code == 200
    assert client.get("/api/v1/employer/jobs", headers=emp_h).status_code == 200
    cand_id = client.get("/api/v1/employer/candidates", headers=emp_h).json()["items"][0]["user_id"]
    assert client.post("/api/v1/employer/messages", headers=emp_h, json={"recipient_id": cand_id, "body": "We would love to interview you!"}).status_code == 201

    # Career interview start
    assert client.post("/api/v1/career/interview/start", json={"role_title": "Billing Assistant", "mode": "pro"}).status_code == 200

    # Community create group, messages, report, block
    grp = client.post("/api/v1/community/groups", headers=learner_h, json={
        "name": "Test Skill Swap Circle", "description": "Share tips safely", "is_skill_swap": True
    })
    assert grp.status_code == 201
    gid = grp.json()["id"]
    assert client.get(f"/api/v1/community/groups/{gid}/messages", headers=learner_h).status_code == 200
    assert client.post("/api/v1/community/report", headers=learner_h, json={"target_type": "message", "target_id": "m1", "reason": "Spam link check"}).status_code == 201
    assert client.post("/api/v1/community/block", headers=learner_h, json={"blocked_id": cand_id}).status_code == 201

    # NGO cohort create, bulk onboard, stipend
    cohort_code = f"COH-{uuid.uuid4().hex[:6].upper()}"
    ch = client.post("/api/v1/ngo/cohorts", headers=ngo_h, json={
        "name": "Nashik Rural Cohort", "cohort_code": cohort_code, "city": "Nashik", "language_code": "mr"
    })
    assert ch.status_code == 201
    cid = ch.json()["id"]
    bo = client.post(f"/api/v1/ngo/cohorts/{cid}/bulk-onboard", headers=ngo_h, json={
        "learners": [{"name": "Sita", "phone": f"+9191111{uuid.uuid4().int % 90000 + 10000}", "city": "Nashik"}]
    })
    assert bo.status_code == 200
    assert bo.json()["added_count"] == 1
    st = client.post("/api/v1/ngo/stipends", headers=ngo_h, json={
        "cohort_group_id": cid, "user_id": cand_id, "amount_inr": 300, "milestone": "Completed module"
    })
    assert st.status_code == 201

    # Admin CMS list, approve lesson, list & resolve report
    lessons = client.get("/api/v1/admin/lessons", headers=admin_h).json()["items"]
    draft_item = next((x for x in lessons if x["status"] != "published"), lessons[0])
    assert client.post(f"/api/v1/admin/lessons/{draft_item['id']}/approve", headers=admin_h).status_code == 200
    reports = client.get("/api/v1/admin/reports", headers=admin_h).json()["items"]
    if reports:
        assert client.patch(f"/api/v1/admin/reports/{reports[0]['id']}", headers=admin_h, json={"status": "resolved", "moderator_note": "Reviewed"}).status_code == 200
