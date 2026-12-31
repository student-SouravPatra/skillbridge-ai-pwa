"""Shared pytest fixtures using an isolated temporary SQLite database."""

from __future__ import annotations

import os
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_tmpdir = tempfile.TemporaryDirectory(prefix="sb_test_")
_db_path = Path(_tmpdir.name) / "test_skillbridge.db"

os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_db_path.as_posix()}"
os.environ["DATABASE_SYNC_URL"] = f"sqlite:///{_db_path.as_posix()}"
os.environ["REDIS_URL"] = ""
os.environ["JWT_SECRET_KEY"] = "test-jwt-secret-key-at-least-32-chars-long"
os.environ["PASSPORT_SIGNING_SECRET"] = "test-passport-secret-key-at-least-32-chars"
os.environ["DEMO_USER_PASSWORD"] = "TestDemo@2026"
os.environ["RATE_LIMIT_ENABLED"] = "false"

from app.core.config import get_settings  # noqa: E402
from app.db.seed import seed_database  # noqa: E402
from app.db.session import reset_engine  # noqa: E402

get_settings.cache_clear()
reset_engine()


@pytest.fixture(scope="session")
def client() -> Iterator[TestClient]:
    import asyncio

    asyncio.run(seed_database())
    from app.main import create_app

    app = create_app()
    with TestClient(app) as tc:
        yield tc


def auth_headers(client: TestClient, email: str, password: str = "TestDemo@2026") -> dict[str, str]:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
