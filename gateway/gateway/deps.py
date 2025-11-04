from typing import Annotated, Generator
from fastapi import Depends
from sqlalchemy.orm import Session

from gateway.db.session import SessionLocal
from gateway.auth import get_current_user


def get_db() -> Generator[Session, None, None]:
    """Get database session dependency."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


DBSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[int, Depends(get_current_user)]
