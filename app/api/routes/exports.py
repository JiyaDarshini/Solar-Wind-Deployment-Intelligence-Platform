"""
API routes for Module 13: Reports & Export System.

Runs the relevant Milestone 2/3 engine(s) for a site, then hands the
result to app.services.export_service to build a downloadable PDF or
Excel file.

Mount in main.py with:
    app.include_router(exports_router, prefix="/api/v1/exports", tags=["exports"])
"""
from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse

from app.models.environmental import SiteLocation, SolarPredictionRequest, WindPredictionRequest
from app.models.suitability import EnergyForecastRequest, SuitabilityFactorsInput
from app.services.deployment_optimization_service import get_deployment_optimization_service
from app.services.energy_forecasting_service import get_energy_forecasting_service
from app.services.environmental_service import get_environmental_service
from app.services.export_service import get_export_service
from app.services.report_service import get_report_service
from app.services.site_suitability_service import get_site_suitability_service
from app.services.solar_prediction_service import get_solar_prediction_service
from app.services.wind_prediction_service import get_wind_prediction_service

router = APIRouter()

ExportFormat = Literal["pdf", "excel"]


async def _build_resource_assessment_report(site_id: str, latitude: float, longitude: float):
    env_service = get_environmental_service()
    site = SiteLocation(site_id=site_id, latitude=latitude, longitude=longitude)
    profile = await env_service.build_environmental_profile(site)

    solar_service = get_solar_prediction_service()
    solar_metrics = solar_service.predict(
        SolarPredictionRequest(site_id=site_id, latitude=latitude, longitude=longitude), profile
    )

    wind_service = get_wind_prediction_service()
    wind_metrics = wind_service.predict(
        WindPredictionRequest(site_id=site_id, latitude=latitude, longitude=longitude), profile
    )

    report_service = get_report_service()
    return await report_service.build_report(site, profile, solar_metrics, wind_metrics)


@router.get("/site-assessment/{site_id}")
async def export_site_assessment_report(
    site_id: str, latitude: float, longitude: float, format: ExportFormat = Query("pdf")
):
    """Site assessment report export (Module 13: Site assessment reports)."""
    try:
        report = await _build_resource_assessment_report(site_id, latitude, longitude)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Report generation failed: {exc}") from exc

    export_service = get_export_service()
    if format == "pdf":
        path = export_service.build_site_assessment_pdf(report)
        media_type = "application/pdf"
    else:
        path = export_service.build_site_assessment_excel(report)
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return FileResponse(path, media_type=media_type, filename=path.split("/")[-1])


@router.get("/solar-report/{site_id}")
async def export_solar_report(
    site_id: str, latitude: float, longitude: float, format: ExportFormat = Query("pdf")
):
    """Solar potential report export (Module 13: Solar potential reports)."""
    try:
        report = await _build_resource_assessment_report(site_id, latitude, longitude)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Report generation failed: {exc}") from exc

    export_service = get_export_service()
    if format == "pdf":
        path = export_service.build_solar_report_pdf(report)
        media_type = "application/pdf"
    else:
        path = export_service.build_solar_report_excel(report)
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return FileResponse(path, media_type=media_type, filename=path.split("/")[-1])


@router.get("/wind-report/{site_id}")
async def export_wind_report(
    site_id: str, latitude: float, longitude: float, format: ExportFormat = Query("pdf")
):
    """Wind potential report export (Module 13: Wind potential reports)."""
    try:
        report = await _build_resource_assessment_report(site_id, latitude, longitude)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Report generation failed: {exc}") from exc

    export_service = get_export_service()
    if format == "pdf":
        path = export_service.build_wind_report_pdf(report)
        media_type = "application/pdf"
    else:
        path = export_service.build_wind_report_excel(report)
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return FileResponse(path, media_type=media_type, filename=path.split("/")[-1])


@router.get("/feasibility-report/{site_id}")
async def export_feasibility_report(
    site_id: str,
    latitude: float,
    longitude: float,
    technology: str = Query("hybrid", pattern="^(solar|wind|hybrid)$"),
    format: ExportFormat = Query("pdf"),
):
    """Feasibility report export (Module 13: Feasibility reports)."""
    suitability_service = get_site_suitability_service()
    try:
        assessment = await suitability_service.assess(
            SuitabilityFactorsInput(
                site_id=site_id, latitude=latitude, longitude=longitude, technology=technology
            )
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Feasibility assessment failed: {exc}") from exc

    export_service = get_export_service()
    if format == "pdf":
        path = export_service.build_feasibility_report_pdf(assessment)
        media_type = "application/pdf"
    else:
        path = export_service.build_feasibility_report_excel(assessment)
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return FileResponse(path, media_type=media_type, filename=path.split("/")[-1])


@router.get("/investment-report/{site_id}")
async def export_investment_report(
    site_id: str,
    latitude: float,
    longitude: float,
    land_area_hectares: float = Query(10.0, gt=0),
    format: ExportFormat = Query("pdf"),
):
    """Investment report export (Module 13: Investment reports) - combines
    the Energy Forecasting Engine (Module 8) and Deployment Optimization
    Engine (Module 9) outputs into one downloadable report."""
    try:
        report = await _build_resource_assessment_report(site_id, latitude, longitude)

        forecasting_service = get_energy_forecasting_service()
        forecast = forecasting_service.forecast(
            EnergyForecastRequest(site_id=site_id),
            solar_metrics=report.solar_metrics,
            wind_metrics=report.wind_metrics,
        )

        suitability_service = get_site_suitability_service()
        assessment = await suitability_service.assess(
            SuitabilityFactorsInput(site_id=site_id, latitude=latitude, longitude=longitude)
        )

        optimization_service = get_deployment_optimization_service()
        optimization = optimization_service.optimize(
            site_id=site_id,
            land_area_hectares=land_area_hectares,
            site_score=assessment.site_score,
            solar_metrics=report.solar_metrics,
            wind_metrics=report.wind_metrics,
        )
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Investment report generation failed: {exc}") from exc

    export_service = get_export_service()
    if format == "pdf":
        path = export_service.build_investment_report_pdf(site_id, forecast, optimization)
        media_type = "application/pdf"
    else:
        path = export_service.build_investment_report_excel(site_id, forecast, optimization)
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return FileResponse(path, media_type=media_type, filename=path.split("/")[-1])
