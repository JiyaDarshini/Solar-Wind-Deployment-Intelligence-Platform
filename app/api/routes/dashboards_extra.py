"""
API routes feeding Module 11's Project Manager Dashboard (feasibility
reports, cost-benefit summary, deployment timeline) and Admin Dashboard
(platform-wide analytics: notification volume, report counts).

Mount in your main.py with:
    app.include_router(dashboards_extra_router, prefix="/api/v1/dashboard", tags=["dashboard"])
"""
from fastapi import APIRouter, HTTPException

from app.services.notification_service import get_notification_service
from app.services.report_service import get_report_service

router = APIRouter()


@router.get("/project-manager/{site_id}")
async def project_manager_summary(site_id: str):
    """Feasibility + cost-benefit summary for a single site, plus recent
    notifications - what the Project Manager Dashboard's 'Feasibility
    reports' and 'Deployment timelines' panels pull from."""
    report_service = get_report_service()
    notification_service = get_notification_service()

    try:
        report = await report_service.get_report(site_id)
        notifications = await notification_service.list_for_site(site_id, limit=10)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Project manager summary failed: {exc}") from exc

    if report is None:
        raise HTTPException(status_code=404, detail="No resource assessment report found for this site yet")

    return {
        "site_id": site_id,
        "report_summary": report,
        "recent_notifications": notifications,
    }


@router.get("/admin/overview")
async def admin_overview():
    """Platform-wide counts backing the Admin Dashboard's 'Platform
    analytics' and 'System monitoring' panels."""
    report_service = get_report_service()

    try:
        recent_reports = await report_service.list_reports(limit=100)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Admin overview failed: {exc}") from exc

    technology_counts = {"solar_only": 0, "wind_only": 0, "hybrid": 0}
    for r in recent_reports:
        has_solar = bool(r.get("solar_metrics"))
        has_wind = bool(r.get("wind_metrics"))
        if has_solar and has_wind:
            technology_counts["hybrid"] += 1
        elif has_solar:
            technology_counts["solar_only"] += 1
        elif has_wind:
            technology_counts["wind_only"] += 1

    return {
        "total_sites_assessed": len(recent_reports),
        "technology_breakdown": technology_counts,
    }
