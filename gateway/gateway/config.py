from pydantic import BaseModel
import os
import logging

class Settings(BaseModel):
    database_url: str = os.getenv("DATABASE_URL", "postgresql+psycopg://app:app@db/parenting")
    redis_url: str = os.getenv("REDIS_URL", "redis://redis:6379/0")
    jwt_issuer: str = os.getenv("JWT_ISSUER", "parenting-assistant")

    # SECURITY: jwt_secret is DEPRECATED - we now use RS256 with key pairs
    # This setting is kept for backwards compatibility but should not be used
    # For JWT signing, use JWT_PRIVATE_PEM and JWT_PUBLIC_PEM environment variables
    @property
    def jwt_secret(self) -> str:
        secret = os.getenv("JWT_SECRET", "")
        if not secret or secret == "dev":
            logging.warning(
                "SECURITY WARNING: JWT_SECRET not set or using default 'dev'. "
                "This is deprecated - use RS256 with JWT_PRIVATE_PEM/JWT_PUBLIC_PEM instead."
            )
            return "dev"  # Fallback for development only
        return secret

# Ensure DATABASE_URL uses psycopg driver for SQLAlchemy compatibility
def _normalize_database_url(url: str) -> str:
    """Convert postgresql:// to postgresql+psycopg:// for SQLAlchemy 2.0+"""
    if url.startswith("postgresql://") or url.startswith("postgres://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
        url = url.replace("postgres://", "postgresql+psycopg://", 1)
    return url

settings = Settings()
settings.database_url = _normalize_database_url(settings.database_url)
