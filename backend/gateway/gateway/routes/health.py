from fastapi import APIRouter, Depends
from sqlalchemy import text

from gateway.deps import DBSession

router = APIRouter()


@router.get("/health")
async def health_check(db: DBSession):
    """Health check endpoint that verifies database connectivity."""
    try:
        # Test database connection
        db.execute(text("SELECT 1"))
        db_status = "healthy"
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    return {
        "status": "healthy",
        "database": db_status,
    }
