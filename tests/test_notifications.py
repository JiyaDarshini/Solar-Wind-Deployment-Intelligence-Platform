def test_create_and_list_notification(client):
    payload = {
        "user_id": "test-user-notif-1",
        "type": "project_notification",
        "severity": "info",
        "title": "Site enrichment complete",
        "message": "Environmental data has been refreshed for Site A.",
    }
    create_resp = client.post("/api/v1/notifications/", json=payload)
    assert create_resp.status_code == 201, create_resp.text
    notification = create_resp.json()
    assert notification["title"] == payload["title"]
    assert notification["is_read"] is False

    list_resp = client.get(f"/api/v1/notifications/user/{payload['user_id']}")
    assert list_resp.status_code == 200
    assert any(n["id"] == notification["id"] for n in list_resp.json())


def test_mark_notification_read(client):
    create_resp = client.post(
        "/api/v1/notifications/",
        json={
            "user_id": "test-user-notif-2",
            "type": "forecast_update",
            "title": "Forecast refreshed",
            "message": "Updated 25-year forecast is available.",
        },
    )
    notification_id = create_resp.json()["id"]

    update_resp = client.patch(
        f"/api/v1/notifications/{notification_id}", json={"is_read": True}
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["is_read"] is True


def test_threshold_check_raises_high_wind_alert(client):
    payload = {
        "user_id": "test-user-notif-3",
        "site_id": "test-site-threshold-1",
        "latitude": 20.0,
        "longitude": 78.0,
        "avg_wind_speed_ms": 30.0,  # above default 25.0 m/s threshold
    }
    resp = client.post("/api/v1/notifications/check-thresholds", json=payload)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert len(body["alerts_raised"]) >= 1
    assert body["alerts_raised"][0]["type"] == "weather_alert"
