def test_export_site_assessment_pdf(client):
    resp = client.get(
        "/api/v1/exports/site-assessment/test-export-site-1",
        params={"latitude": 28.6139, "longitude": 77.2090, "format": "pdf"},
    )
    assert resp.status_code == 200, resp.text
    assert resp.headers["content-type"] == "application/pdf"


def test_export_solar_report_excel(client):
    resp = client.get(
        "/api/v1/exports/solar-report/test-export-site-2",
        params={"latitude": 19.0760, "longitude": 72.8777, "format": "excel"},
    )
    assert resp.status_code == 200, resp.text
    assert "spreadsheetml" in resp.headers["content-type"]
