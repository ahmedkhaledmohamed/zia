"""
Legacy users endpoint - DEPRECATED.

User creation is now handled exclusively through the /v1/auth/apple endpoint
which verifies Apple ID tokens before creating users.

This endpoint is kept for backwards compatibility but is no longer exposed.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from gateway.db.session import SessionLocal
from gateway.db import models
from pydantic import BaseModel

router = APIRouter(tags=["users"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class UpsertUserIn(BaseModel):
    apple_sub: str

class UserOut(BaseModel):
    id: int
    apple_sub: str
    class Config:
        from_attributes = True

# SECURITY: This endpoint has been removed.
# User creation is now handled exclusively through /v1/auth/apple
# which verifies the Apple ID token before creating/returning a user.
#
# @router.post("/users/upsert", response_model=UserOut)
# def upsert_user(inp: UpsertUserIn, db: Session = Depends(get_db)):
#     ...
#
# If you need this endpoint, add authentication:
# user_id: int = Depends(get_current_user)
