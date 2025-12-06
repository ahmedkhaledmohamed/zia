from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from gateway.db.session import SessionLocal
from gateway.db import models
from gateway.auth.dependencies import get_current_user
from pydantic import BaseModel, Field
from typing import List

router = APIRouter(tags=["households"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class HouseholdPrefs(BaseModel):
    adults: int = 2
    kidsAges: List[int] = Field(default_factory=list)
    allergies: List[str] = Field(default_factory=list)
    cuisines: List[str] = Field(default_factory=list)

class UpsertHouseholdIn(BaseModel):
    prefs: HouseholdPrefs
    # user_id is now obtained from JWT authentication

class HouseholdOut(BaseModel):
    id: int
    user_id: int
    prefs: HouseholdPrefs
    class Config:
        from_attributes = True

@router.post("/households/upsert", response_model=HouseholdOut)
def upsert_household(
    inp: UpsertHouseholdIn,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upsert household preferences for the authenticated user."""
    h = (db.query(models.Household)
            .filter(models.Household.user_id == user_id)
            .one_or_none())
    if not h:
        h = models.Household(user_id=user_id, prefs=inp.prefs.model_dump())
        db.add(h)
    else:
        h.prefs = inp.prefs.model_dump()
    db.commit()
    db.refresh(h)
    return h

@router.get("/households/me", response_model=HouseholdOut)
def get_household(
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get household preferences for the authenticated user."""
    h = (db.query(models.Household)
            .filter(models.Household.user_id == user_id)
            .one_or_none())
    if not h:
        raise HTTPException(status_code=404, detail="Household not found")
    return h
