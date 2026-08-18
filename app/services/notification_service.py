"""
Module 12: Notification & Alert System.

Async, Motor-backed MongoDB service providing CRUD for notifications plus
threshold-based checks that turn a site's latest environmental/solar/wind
readings into weather alerts and environmental risk alerts. Follows the
same persistence pattern as app/services/report_service.py (Milestone 2).
"""
import logging
from datetime import datetime
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import get_settings
from app.models.notification import (
    Notification,
    NotificationCreate,
    NotificationSeverity,
    NotificationType,
    ThresholdCheckRequest,
    ThresholdCheckResult,
)

logger = logging.getLogger(__name__)
settings = get_settings()


class NotificationService:
    def __init__(self):
        self._client = AsyncIOMotorClient(settings.MONGO_URI)
        self._db = self._client[settings.MONGO_DB_NAME]
        self._collection = self._db["notifications"]

    async def create(self, payload: NotificationCreate) -> Notification:
        notification = Notification(**payload.model_dump())
        try:
            await self._collection.insert_one(notification.model_dump(mode="json"))
        except Exception as exc:  # noqa: BLE001 - persistence must never crash the API response
            logger.error("Failed to persist notification: %s", exc)
        return notification

    async def get(self, notification_id: str) -> Optional[dict]:
        return await self._collection.find_one({"id": notification_id}, {"_id": 0})

    async def list_for_user(
        self,
        user_id: str,
        unread_only: bool = False,
        limit: int = 50,
    ) -> list[dict]:
        query: dict = {"user_id": user_id}
        if unread_only:
            query["is_read"] = False
        cursor = self._collection.find(query, {"_id": 0}).sort("created_at", -1).limit(limit)
        return [doc async for doc in cursor]

    async def mark_read(self, notification_id: str, is_read: bool = True) -> Optional[dict]:
        await self._collection.update_one({"id": notification_id}, {"$set": {"is_read": is_read}})
        return await self.get(notification_id)

    async def delete(self, notification_id: str) -> bool:
        result = await self._collection.delete_one({"id": notification_id})
        return result.deleted_count > 0

    # ---------- Threshold-based alert generation ----------

    async def check_thresholds(self, request: ThresholdCheckRequest) -> ThresholdCheckResult:
        """
        Compares a site's latest cached metrics against configured
        thresholds and raises weather / environmental-risk alerts as
        needed (feeds the "Weather alerts" and "Environmental risk
        alerts" tasks from Module 12).
        """
        alerts: list[Notification] = []

        if (
            request.avg_wind_speed_ms is not None
            and request.avg_wind_speed_ms >= settings.ALERT_WIND_SPEED_THRESHOLD_MS
        ):
            alerts.append(
                await self.create(
                    NotificationCreate(
                        user_id=request.user_id,
                        project_id=request.project_id,
                        site_id=request.site_id,
                        type=NotificationType.WEATHER_ALERT,
                        severity=NotificationSeverity.WARNING,
                        title="High wind speed detected",
                        message=(
                            f"Average wind speed of {request.avg_wind_speed_ms} m/s at site "
                            f"{request.site_id} exceeds the safety threshold of "
                            f"{settings.ALERT_WIND_SPEED_THRESHOLD_MS} m/s."
                        ),
                        metadata={
                            "latitude": request.latitude,
                            "longitude": request.longitude,
                            "avg_wind_speed_ms": request.avg_wind_speed_ms,
                        },
                    )
                )
            )

        if (
            request.avg_solar_irradiance_kwh_m2_day is not None
            and request.avg_solar_irradiance_kwh_m2_day <= settings.ALERT_LOW_IRRADIANCE_THRESHOLD
        ):
            alerts.append(
                await self.create(
                    NotificationCreate(
                        user_id=request.user_id,
                        project_id=request.project_id,
                        site_id=request.site_id,
                        type=NotificationType.ENVIRONMENTAL_RISK_ALERT,
                        severity=NotificationSeverity.INFO,
                        title="Low solar irradiance",
                        message=(
                            f"Average solar irradiance of {request.avg_solar_irradiance_kwh_m2_day} "
                            f"kWh/m2/day at site {request.site_id} is at or below the "
                            f"{settings.ALERT_LOW_IRRADIANCE_THRESHOLD} kWh/m2/day planning threshold."
                        ),
                        metadata={
                            "latitude": request.latitude,
                            "longitude": request.longitude,
                            "avg_solar_irradiance_kwh_m2_day": request.avg_solar_irradiance_kwh_m2_day,
                        },
                    )
                )
            )

        return ThresholdCheckResult(
            site_id=request.site_id,
            alerts_raised=alerts,
            checked_at=datetime.utcnow(),
        )


_notification_service_singleton: Optional[NotificationService] = None


def get_notification_service() -> NotificationService:
    global _notification_service_singleton
    if _notification_service_singleton is None:
        _notification_service_singleton = NotificationService()
    return _notification_service_singleton
