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

@router.post("/users/upsert", response_model=UserOut)
def upsert_user(inp: UpsertUserIn, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.apple_sub == inp.apple_sub).one_or_none()
    if not user:
        user = models.User(apple_sub=inp.apple_sub)
        db.add(user)
        db.commit()
        db.refresh(user)
    return user
