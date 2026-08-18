"""
Unit tests for the Export Service (Module 13) - verifies PDF and Excel
bytes are actually generated without needing a live server.
"""
from datetime import datetime

from app.models.environmental import (
    ClimateSummary, EnvironmentalProfile, ResourceAssessmentReport, SiteLocation, SolarMetrics, TerrainSummary,
)
from app.services.export_service import ExportService


def _sample_report() -> ResourceAssessmentReport:
    site = SiteLocation(site_id="test-site", latitude=28.6139, longitude=77.2090)
    climate = ClimateSummary(
        site_id="test-site", period_start=datetime.utcnow().date(), period_end=datetime.utcnow().date(),
        avg_temperature_c=28.0, total_rainfall_mm=800, avg_cloud_cover_pct=30, avg_solar_irradiance_kwh_m2_day=5.5,
        avg_wind_speed_ms=4.0,
    )
    terrain = TerrainSummary(site_id="test-site", elevation_m=200, slope_degrees=3, aspect_degrees=180)
    profile = EnvironmentalProfile(site=site, climate=climate, terrain=terrain, generated_at=datetime.utcnow())
    solar_metrics = SolarMetrics(
        site_id="test-site", annual_irradiance_kwh_m2=2000, peak_sun_hours=5.5, expected_energy_output_mwh_year=1500,
        capacity_factor_pct=28.0, performance_ratio_pct=80, shading_loss_pct=2, monthly_generation_mwh=[125.0] * 12,
    )
    return ResourceAssessmentReport(site=site, environmental_profile=profile, solar_metrics=solar_metrics, generated_at=datetime.utcnow())


def test_pdf_export_produces_nonempty_bytes():
    service = ExportService()
    pdf_bytes = service.export_site_assessment_pdf(_sample_report())
    assert isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 500
    assert pdf_bytes[:4] == b"%PDF"


def test_excel_export_produces_valid_xlsx():
    service = ExportService()
    xlsx_bytes = service.export_site_assessment_excel(_sample_report())
    assert isinstance(xlsx_bytes, bytes)
    assert len(xlsx_bytes) > 500
    # XLSX files are zip archives - check the zip magic number
    assert xlsx_bytes[:2] == b"PK"
