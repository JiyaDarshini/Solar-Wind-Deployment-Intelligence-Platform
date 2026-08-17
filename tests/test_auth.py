def test_register_new_user(client, unique_email):
    payload = {
        "email": unique_email,
        "full_name": "Register Test",
        "password": "SuperSecret123",
        "role": "gis_analyst",
    }
    resp = client.post("/api/auth/register", json=payload)
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["email"] == unique_email
    assert body["role"] == "gis_analyst"


def test_duplicate_registration_rejected(client, unique_email):
    payload = {
        "email": unique_email,
        "full_name": "Duplicate Test",
        "password": "SuperSecret123",
    }
    first = client.post("/api/auth/register", json=payload)
    assert first.status_code == 201

    second = client.post("/api/auth/register", json=payload)
    assert second.status_code == 400


def test_login_and_get_me(client, registered_user_tokens):
    _token, headers = registered_user_tokens
    resp = client.get("/api/auth/me", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["role"] == "project_manager"


def test_me_requires_authentication(client):
    resp = client.get("/api/auth/me")
    assert resp.status_code == 401
