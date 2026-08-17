def test_create_and_list_project(client, registered_user_tokens):
    _token, headers = registered_user_tokens

    create_resp = client.post(
        "/api/projects/",
        json={"name": "Rajasthan Solar Corridor", "region": "Rajasthan, IN"},
        headers=headers,
    )
    assert create_resp.status_code == 201, create_resp.text
    project = create_resp.json()
    assert project["name"] == "Rajasthan Solar Corridor"

    list_resp = client.get("/api/projects/", headers=headers)
    assert list_resp.status_code == 200
    assert any(p["id"] == project["id"] for p in list_resp.json())


def test_register_site_under_project(client, registered_user_tokens):
    _token, headers = registered_user_tokens

    project_resp = client.post(
        "/api/projects/",
        json={"name": "Tamil Nadu Wind Belt", "region": "Tamil Nadu, IN"},
        headers=headers,
    )
    project_id = project_resp.json()["id"]

    site_resp = client.post(
        f"/api/projects/{project_id}/sites/",
        json={
            "name": "Site A",
            "latitude": 9.9252,
            "longitude": 78.1198,
            "land_area_hectares": 12.5,
        },
        headers=headers,
    )
    assert site_resp.status_code == 201, site_resp.text
    site = site_resp.json()
    assert site["project_id"] == project_id
    assert site["latitude"] == 9.9252
