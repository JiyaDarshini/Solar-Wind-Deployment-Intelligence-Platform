"""
Milestone 4 - Unified application entrypoint.

Wires together everything that used to live in two separate FastAPI apps:
  - backend/app/main.py  (Milestone 1: auth, users, projects, sites)
  - (no unified entrypoint existed yet for app/api/routes/* - Milestone 2/3
     routers were only documented as "mount with app.include_router(...)")

Run with:
    uvicorn app.main:app --reload

Or via Docker Compose (see docker-compose.yml / Dockerfile at repo root).
"""
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

from app.core.config import get_settings
from app.core.database import Base, engine

# ---------- Auth / RBAC / Project & Site management (Milestone 1) ----------
from app.auth.routers import auth as auth_router
from app.auth.routers import users as users_router
from app.auth.routers import projects as projects_router
from app.auth.routers import sites as sites_router

# ---------- Environmental Intelligence & Resource Prediction (Milestone 2) ----------
from app.api.routes import environmental as environmental_routes
from app.api.routes import solar as solar_routes
from app.api.routes import wind as wind_routes
from app.api.routes import reports as reports_routes

# ---------- Site Intelligence & Optimization (Milestone 3) ----------
from app.api.routes import suitability as suitability_routes
from app.api.routes import forecasting as forecasting_routes
from app.api.routes import optimization as optimization_routes
from app.api.routes import dashboard as dashboard_routes

# ---------- Analytics, Notifications & Exports (Milestone 4) ----------
from app.api.routes import notifications as notifications_routes
from app.api.routes import exports as exports_routes

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("swdi")

settings = get_settings()

# Create Postgres/PostGIS tables (simple create_all for now; migrate to Alembic
# for zero-downtime production schema changes in a future milestone).
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "AI-powered platform recommending optimal solar & wind deployment "
        "locations. Milestone 4: unified backend, notifications, reports & "
        "export, final integration and deployment."
    ),
    version="0.4.0",
)

app.add_middleware(SessionMiddleware, secret_key=settings.SECRET_KEY)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS or [settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- Auth / RBAC / Project & Site management ----------
app.include_router(auth_router.router)
app.include_router(users_router.router)
app.include_router(projects_router.router)
app.include_router(sites_router.router)
app.include_router(sites_router.site_router)

# ---------- Environmental Intelligence & Resource Prediction ----------
app.include_router(environmental_routes.router, prefix="/api/v1/environmental", tags=["Environmental"])
app.include_router(solar_routes.router, prefix="/api/v1/solar", tags=["Solar"])
app.include_router(wind_routes.router, prefix="/api/v1/wind", tags=["Wind"])
app.include_router(reports_routes.router, prefix="/api/v1/reports", tags=["Reports"])

# ---------- Site Intelligence & Optimization ----------
app.include_router(suitability_routes.router, prefix="/api/v1/suitability", tags=["Suitability"])
app.include_router(forecasting_routes.router, prefix="/api/v1/forecasting", tags=["Forecasting"])
app.include_router(optimization_routes.router, prefix="/api/v1/optimization", tags=["Optimization"])
app.include_router(dashboard_routes.router, prefix="/api/v1/dashboard", tags=["Dashboard"])

# ---------- Analytics, Notifications & Exports ----------
app.include_router(notifications_routes.router, prefix="/api/v1/notifications", tags=["Notifications"])
app.include_router(exports_routes.router, prefix="/api/v1/exports", tags=["Exports"])


@app.get("/api/health", tags=["Health"])
def health_check():
    return {"status": "ok", "environment": settings.ENVIRONMENT, "version": app.version}


@app.get("/", tags=["Health"])
def root():
    return {
        "service": settings.APP_NAME,
        "status": "running",
        "docs": "/docs",
        "health": "/api/health",
    }
