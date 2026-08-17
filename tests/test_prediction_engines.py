def test_solar_prediction_endpoint(client):
    payload = {
        "site_id": "test-site-solar-1",
        "latitude": 26.9124,
        "longitude": 75.7873,
    }
    resp = client.post("/api/v1/solar/predict", json=payload)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["site_id"] == payload["site_id"]
    assert body["capacity_factor_pct"] >= 0
    assert len(body["monthly_generation_mwh"]) == 12


def test_wind_prediction_endpoint(client):
    payload = {
        "site_id": "test-site-wind-1",
        "latitude": 22.2587,
        "longitude": 71.1924,
    }
    resp = client.post("/api/v1/wind/predict", json=payload)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["site_id"] == payload["site_id"]
    assert body["turbine_suitability"] is not None


def test_suitability_assessment_endpoint(client):
    payload = {
        "site_id": "test-site-suitability-1",
        "latitude": 21.1702,
        "longitude": 72.8311,
        "technology": "hybrid",
    }
    resp = client.post("/api/v1/suitability/assess", json=payload)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["site_id"] == payload["site_id"]
    assert 0 <= body["site_score"]["overall_deployment_score"] <= 100
