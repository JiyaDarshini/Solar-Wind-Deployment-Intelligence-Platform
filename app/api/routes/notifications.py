"""
API routes for Module 12: Notification & Alert System.

Mount in main.py with:
    app.include_router(notifications_router, prefix="/api/v1/notifications", tags=["notifications"])
"""
from fastapi import APIRouter, HTTPException

from app.models.notification import (
    Notification,
    NotificationCreate,
    NotificationUpdate,
    ThresholdCheckRequest,
    ThresholdCheckResult,
)
from app.services.notification_service import get_notification_service

router = APIRouter()


@router.post("/", response_model=Notification, status_code=201)
async def create_notification(payload: NotificationCreate):
    """Create a notification directly (project notifications, forecast updates, etc.)."""
    service = get_notification_service()
    return await service.create(payload)


@router.get("/user/{user_id}")
async def list_notifications_for_user(user_id: str, unread_only: bool = False, limit: int = 50):
    service = get_notification_service()
    return await service.list_for_user(user_id, unread_only=unread_only, limit=limit)


@router.get("/{notification_id}")
async def get_notification(notification_id: str):
    service = get_notification_service()
    notification = await service.get(notification_id)
    if notification is None:
        raise HTTPException(status_code=404, detail="Notification not found")
    return notification


@router.patch("/{notification_id}")
async def update_notification(notification_id: str, payload: NotificationUpdate):
    service = get_notification_service()
    if payload.is_read is None:
        raise HTTPException(status_code=400, detail="Nothing to update")
    updated = await service.mark_read(notification_id, is_read=payload.is_read)
    if updated is None:
        raise HTTPException(status_code=404, detail="Notification not found")
    return updated


@router.delete("/{notification_id}", status_code=204)
async def delete_notification(notification_id: str):
    service = get_notification_service()
    deleted = await service.delete(notification_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Notification not found")
    return None


@router.post("/check-thresholds", response_model=ThresholdCheckResult)
async def check_thresholds(request: ThresholdCheckRequest):
    """
    Runs threshold checks (high wind speed, low solar irradiance, etc.)
    against a site's latest metrics and raises alerts as needed.
    """
    service = get_notification_service()
    return await service.check_thresholds(request)
