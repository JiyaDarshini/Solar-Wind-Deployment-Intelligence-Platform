"""
Pydantic schemas for Module 12: Notification & Alert System.
"""
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel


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


class Notification(BaseModel):
    id: Optional[str] = None
    site_id: Optional[str] = None
    project_id: Optional[str] = None
    user_id: Optional[str] = None
    type: NotificationType
    severity: NotificationSeverity = NotificationSeverity.INFO
    title: str
    message: str
    read: bool = False
    created_at: datetime


class CreateNotificationRequest(BaseModel):
    site_id: Optional[str] = None
    project_id: Optional[str] = None
    user_id: Optional[str] = None
    type: NotificationType
    severity: NotificationSeverity = NotificationSeverity.INFO
    title: str
    message: str


class WeatherAlertCheckRequest(BaseModel):
    site_id: str
    latitude: float
    longitude: float
    user_id: Optional[str] = None
