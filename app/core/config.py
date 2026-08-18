"""
Milestone 4 - Unified core configuration.

This is the single source of truth for application settings, merging what
used to be two separate config files:
  - backend/app/config.py   (Milestone 1: DB, JWT, Google OAuth2, frontend)
  - app/core/config.py      (Milestone 2/3: Mongo, Redis, external APIs, ML)

If a field existed in both with a different meaning (e.g. NASA_POWER_BASE_URL
was "climatology" in Milestone 1 and "daily point" in Milestone 2), both are
kept under distinct names below so neither pipeline silently breaks - see
NASA_POWER_BASE_URL vs NASA_POWER_CLIMATOLOGY_BASE_URL.
"""
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- Core app ---
    APP_NAME: str = "Solar & Wind Deployment Intelligence Platform API"
    ENVIRONMENT: str = "development"
    FRONTEND_URL: str = "http://localhost:3000"
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]

    # --- Primary database (PostgreSQL + PostGIS) ---
    # Docker Compose sets this to point at the "db" service (see docker-compose.yml).
    DATABASE_URL: str = "postgresql://swdi_user:swdi_password@localhost:5432/swdi_db"

    # --- Secondary database (MongoDB) - notifications, reports, exports ---
    MONGO_URI: str = "mongodb://localhost:27017"
    MONGO_DB_NAME: str = "solarwind_env"

    # --- Cache / broker ---
    REDIS_URL: str = "redis://localhost:6379/0"
    ENV_DATA_CACHE_TTL_SECONDS: int = 60 * 60 * 6  # 6 hours

    # --- JWT / Auth ---
    SECRET_KEY: str = "change-this-to-a-long-random-secret-key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # --- Google OAuth2 ---
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/auth/oauth/google/callback"

    # --- External data source APIs ---
    # Used by app/services/environmental_service.py (Milestone 2 solar/wind pipeline)
    NASA_POWER_BASE_URL: str = "https://power.larc.nasa.gov/api/temporal/daily/point"
    # Used by app/services/environmental_data.py (Milestone 1 site-enrichment shortcut)
    NASA_POWER_CLIMATOLOGY_BASE_URL: str = (
        "https://power.larc.nasa.gov/api/temporal/climatology/point"
    )
    OPEN_METEO_BASE_URL: str = "https://api.open-meteo.com/v1/forecast"
    OPENWEATHER_API_KEY: str = ""
    OPENWEATHER_BASE_URL: str = "https://api.openweathermap.org/data/2.5"
    COPERNICUS_SENTINEL_CLIENT_ID: str = ""
    COPERNICUS_SENTINEL_CLIENT_SECRET: str = ""
    SENTINEL_HUB_BASE_URL: str = "https://services.sentinel-hub.com"
    GLOBAL_WIND_ATLAS_BASE_URL: str = "https://globalwindatlas.info/api"
    OSM_OVERPASS_URL: str = "https://overpass-api.de/api/interpreter"

    # --- ML model artifact paths (produced by app/ml/train_*.py) ---
    SOLAR_MODEL_PATH: str = "app/ml/artifacts/solar_potential_model.joblib"
    WIND_MODEL_PATH: str = "app/ml/artifacts/wind_potential_model.joblib"

    # --- Notification & Alert System (Module 12) ---
    NOTIFICATION_POLL_INTERVAL_SECONDS: int = 300
    ALERT_WIND_SPEED_THRESHOLD_MS: float = 25.0  # high-wind risk alert
    ALERT_LOW_IRRADIANCE_THRESHOLD: float = 3.0  # kWh/m2/day

    # --- Export System (Module 13) ---
    EXPORT_TMP_DIR: str = "/tmp/swdi_exports"

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
