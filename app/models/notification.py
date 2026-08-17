"""
Pydantic schemas for Module 12: Notification & Alert System.

Covers weather alerts, site suitability updates, environmental risk
alerts, forecast updates, and project notifications - all persisted to
MongoDB (the "Secondary Database") since they're semi-structured,
append-heavy documents.
"""
import uuid
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class NotificationType(str, Enum):
    WEATHER_ALERT = "weather_alert"
    SITE_SUITABILITY_UPDATE = "site_suitability_update"
    ENVIRONMENTAL_RISK_ALERT = "environmental_risk_alert"
    FORECAST_UPDATE = "forecast_update"
    PROJECT_NOTIFICATION = "project_notification"


class NotificationSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


def _gen_id() -> str:
    return str(uuid.uuid4())


class NotificationCreate(BaseModel):
    user_id: str
    project_id: Optional[str] = None
    site_id: Optional[str] = None
    type: NotificationType
    severity: NotificationSeverity = NotificationSeverity.INFO
    title: str
    message: str
    metadata: dict = Field(default_factory=dict)


class Notification(NotificationCreate):
    id: str = Field(default_factory=_gen_id)
    is_read: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)


class NotificationUpdate(BaseModel):
    is_read: Optional[bool] = None


# ---------- Threshold-based alert checks ----------
# Feeds the "weather alerts" / "environmental risk alerts" tasks: given a
# site's latest environmental/solar/wind metrics, decide whether an alert
# should be raised.

class ThresholdCheckRequest(BaseModel):
    user_id: str
    site_id: str
    project_id: Optional[str] = None
    latitude: float
    longitude: float
    avg_wind_speed_ms: Optional[float] = None
    avg_solar_irradiance_kwh_m2_day: Optional[float] = None


class ThresholdCheckResult(BaseModel):
    site_id: str
    alerts_raised: list[Notification]
    checked_at: datetime = Field(default_factory=datetime.utcnow)
