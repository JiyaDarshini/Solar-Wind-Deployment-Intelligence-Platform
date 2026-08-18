"""
Milestone 4 - Unified SQLAlchemy engine/session for the primary
PostgreSQL + PostGIS database.

Moved from backend/app/database.py during the Milestone 4 codebase
unification. Everything that used to `from app.database import ...`
now does `from app.core.database import ...`.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.core.config import get_settings

settings = get_settings()

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI dependency that yields a DB session and closes it afterwards."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
