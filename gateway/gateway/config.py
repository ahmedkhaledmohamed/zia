from pydantic import BaseModel
import os

class Settings(BaseModel):
    database_url: str = os.getenv("DATABASE_URL", "postgresql+psycopg://app:app@db/parenting")
    redis_url: str = os.getenv("REDIS_URL", "redis://redis:6379/0")
    jwt_secret: str = os.getenv("JWT_SECRET", "dev")
    jwt_issuer: str = os.getenv("JWT_ISSUER", "parenting-assistant")

# Ensure DATABASE_URL uses psycopg driver for SQLAlchemy compatibility
def _normalize_database_url(url: str) -> str:
    """Convert postgresql:// to postgresql+psycopg:// for SQLAlchemy 2.0+"""
    if url.startswith("postgresql://") or url.startswith("postgres://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
        url = url.replace("postgres://", "postgresql+psycopg://", 1)
    return url

settings = Settings()
settings.database_url = _normalize_database_url(settings.database_url)
