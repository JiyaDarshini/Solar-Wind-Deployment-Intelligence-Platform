"""
Unit tests for the Deployment Optimization Engine (Module 9).
"""
from datetime import datetime

from app.models.environmental import SolarMetrics, WindMetrics
from app.models.suitability import ScoreBreakdown, SiteScore, SuitabilityCategory
from app.services.deployment_optimization_service import DeploymentOptimizationService


def _sample_site_score(overall: float = 75.0) -> SiteScore:
    return SiteScore(
        site_id="test-site",
        solar_suitability_score=70.0,
        wind_suitability_score=None,
        infrastructure_score=65.0,
        investment_score=70.0,
        overall_deployment_score=overall,
        category=SuitabilityCategory.HIGHLY_SUITABLE,
        breakdown=ScoreBreakdown(
            renewable_resource_availability=80, geographic_suitability=75,
            infrastructure_accessibility=65, environmental_impact=90, economic_feasibility=60,
        ),
        generated_at=datetime.utcnow(),
    )


def _solar_metrics(cf: float) -> SolarMetrics:
    return SolarMetrics(
        site_id="test-site", annual_irradiance_kwh_m2=2000, peak_sun_hours=5.5,
        expected_energy_output_mwh_year=1500, capacity_factor_pct=cf, performance_ratio_pct=80,
        shading_loss_pct=2, monthly_generation_mwh=[125.0] * 12,
    )


def _wind_metrics(cf: float) -> WindMetrics:
    return WindMetrics(
        site_id="test-site", average_wind_speed_ms=7.5, wind_power_density_w_m2=350,
        turbulence_intensity_pct=12, capacity_factor_pct=cf, expected_annual_energy_production_mwh=9000,
        turbine_suitability="Highly Suitable - IEC Class II site", monthly_generation_mwh=[750.0] * 12,
    )


def test_solar_only_recommends_solar():
    service = DeploymentOptimizationService()
    result = service.optimize(
        site_id="test-site", land_area_hectares=10, site_score=_sample_site_score(),
        solar_metrics=_solar_metrics(30.0), wind_metrics=None,
    )
    assert result.technology_recommendation.recommended_technology == "solar"
    assert result.technology_recommendation.solar_capacity_mw > 0
    assert result.technology_recommendation.wind_capacity_mw == 0


def test_comparable_resources_recommend_hybrid():
    service = DeploymentOptimizationService()
    # solar CF near its ceiling (35) and wind CF near its ceiling (55) proportionally
    result = service.optimize(
        site_id="test-site", land_area_hectares=10, site_score=_sample_site_score(),
        solar_metrics=_solar_metrics(30.0), wind_metrics=_wind_metrics(47.0),
    )
    assert result.technology_recommendation.recommended_technology == "hybrid"
    assert result.technology_recommendation.hybrid_ratio_solar_pct is not None


def test_expansion_plan_has_three_phases_summing_to_total():
    service = DeploymentOptimizationService()
    result = service.optimize(
        site_id="test-site", land_area_hectares=10, site_score=_sample_site_score(),
        solar_metrics=_solar_metrics(30.0), wind_metrics=None,
    )
    assert len(result.expansion_plan) == 3
    total_phased = sum(step.capacity_mw for step in result.expansion_plan)
    assert abs(total_phased - result.optimal_capacity_mw) < 0.1
