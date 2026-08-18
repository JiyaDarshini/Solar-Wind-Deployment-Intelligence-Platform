"""
Shared pytest fixtures for the Milestone 4 test suite.

These tests exercise the real FastAPI app end-to-end, so they expect the
supporting services to be reachable:
    docker compose up -d db mongo redis

then, from the repo root, with the same environment variables the app
itself would use (see .env.example):
    pytest

This mirrors how the GitHub Actions CI workflow runs them (see
.github/workflows/ci.yml), which spins up Postgres+PostGIS, MongoDB, and
Redis as service containers before invoking pytest.
"""
import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def unique_email():
    """A fresh email per test so re-running the suite against a
    persistent dev database doesn't collide on 'already registered'."""
    return f"pytest_{uuid.uuid4().hex[:10]}@example.com"


@pytest.fixture()
def registered_user_tokens(client: TestClient, unique_email: str):
    """Registers a user and returns (access_token, headers)."""
    register_payload = {
        "email": unique_email,
        "full_name": "Pytest User",
        "password": "SuperSecret123",
        "role": "project_manager",
        "organization": "SWDI Test Suite",
    }
    resp = client.post("/api/auth/register", json=register_payload)
    assert resp.status_code == 201, resp.text

    login_resp = client.post(
        "/api/auth/login",
        data={"username": unique_email, "password": "SuperSecret123"},
    )
    assert login_resp.status_code == 200, login_resp.text
    token = login_resp.json()["access_token"]
    return token, {"Authorization": f"Bearer {token}"}
