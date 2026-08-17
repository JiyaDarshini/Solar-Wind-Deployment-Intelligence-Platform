"""
Unit tests for the Site Scoring Engine (Module 10). These don't require
network access or a database, so they run reliably in CI.
"""
from app.models.environmental import SolarMetrics, WindMetrics
from app.services.site_scoring_service import SiteScoringService


def _sample_solar_metrics(capacity_factor_pct: float) -> SolarMetrics:
    return SolarMetrics(
        site_id="test-site",
        annual_irradiance_kwh_m2=2000,
        peak_sun_hours=5.5,
        expected_energy_output_mwh_year=1500,
        capacity_factor_pct=capacity_factor_pct,
        performance_ratio_pct=80,
        shading_loss_pct=2,
        monthly_generation_mwh=[125.0] * 12,
    )


def _sample_wind_metrics(capacity_factor_pct: float) -> WindMetrics:
    return WindMetrics(
        site_id="test-site",
        average_wind_speed_ms=7.5,
        wind_power_density_w_m2=350,
        turbulence_intensity_pct=12,
        capacity_factor_pct=capacity_factor_pct,
        expected_annual_energy_production_mwh=9000,
        turbine_suitability="Highly Suitable - IEC Class II site",
        monthly_generation_mwh=[750.0] * 12,
    )


def test_score_weights_sum_to_expected_range():
    """A site with strong resources, flat terrain, good access, no
    protected-zone conflict, and known costs should land in the upper
    scoring bands (Highly Suitable or Excellent)."""
    service = SiteScoringService()
    score = service.score_site(
        site_id="test-site",
        slope_degrees=2.0,
        accessibility_score=85.0,
        solar_metrics=_sample_solar_metrics(30.0),
        wind_metrics=None,
        land_cost_usd_per_hectare=5000,
        grid_connection_cost_estimate_usd=200_000,
        protected_land_conflict=False,
    )
    assert 0 <= score.overall_deployment_score <= 100
    assert score.category.value in ("Excellent", "Highly Suitable")


def test_protected_zone_conflict_lowers_score():
    service = SiteScoringService()
    score_without_conflict = service.score_site(
        site_id="test-site", slope_degrees=5.0, accessibility_score=70.0,
        solar_metrics=_sample_solar_metrics(25.0), wind_metrics=None, protected_land_conflict=False,
    )
    score_with_conflict = service.score_site(
        site_id="test-site", slope_degrees=5.0, accessibility_score=70.0,
        solar_metrics=_sample_solar_metrics(25.0), wind_metrics=None, protected_land_conflict=True,
    )
    assert score_with_conflict.overall_deployment_score < score_without_conflict.overall_deployment_score


def test_hybrid_resource_score_averages_solar_and_wind():
    service = SiteScoringService()
    score = service.score_site(
        site_id="test-site", slope_degrees=3.0, accessibility_score=60.0,
        solar_metrics=_sample_solar_metrics(30.0), wind_metrics=_sample_wind_metrics(40.0),
        protected_land_conflict=False,
    )
    assert score.solar_suitability_score is not None
    assert score.wind_suitability_score is not None
    assert score.breakdown.renewable_resource_availability > 0


def test_steep_slope_reduces_geographic_score():
    service = SiteScoringService()
    flat_score = service.score_site(
        site_id="test-site", slope_degrees=1.0, accessibility_score=70.0,
        solar_metrics=_sample_solar_metrics(25.0), wind_metrics=None, protected_land_conflict=False,
    )
    steep_score = service.score_site(
        site_id="test-site", slope_degrees=20.0, accessibility_score=70.0,
        solar_metrics=_sample_solar_metrics(25.0), wind_metrics=None, protected_land_conflict=False,
    )
    assert steep_score.breakdown.geographic_suitability < flat_score.breakdown.geographic_suitability
