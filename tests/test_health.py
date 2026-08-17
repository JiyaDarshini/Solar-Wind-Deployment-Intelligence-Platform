"""
Regression test for a known Milestone 4 bug: this file used to import
`from main import app`, which only worked if pytest happened to be run
from inside the old backend/ directory. Now that everything lives under
the unified app/ package, it must import `from app.main import app`.
"""
from app.main import app  # noqa: F401  (import-path regression check)


def test_health_check(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "environment" in body


def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "running"
