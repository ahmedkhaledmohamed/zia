from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from gateway.db.session import SessionLocal
from gateway.db import models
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
    user_id: int
    prefs: HouseholdPrefs

class HouseholdOut(BaseModel):
    id: int
    user_id: int
    prefs: HouseholdPrefs
    class Config:
        from_attributes = True

@router.post("/households/upsert", response_model=HouseholdOut)
def upsert_household(inp: UpsertHouseholdIn, db: Session = Depends(get_db)):
    h = (db.query(models.Household)
            .filter(models.Household.user_id == inp.user_id)
            .one_or_none())
    if not h:
        h = models.Household(user_id=inp.user_id, prefs=inp.prefs.model_dump())
        db.add(h)
    else:
        h.prefs = inp.prefs.model_dump()
    db.commit()
    db.refresh(h)
    return h

@router.get("/households/by_user/{user_id}", response_model=HouseholdOut)
def get_household(user_id: int, db: Session = Depends(get_db)):
    h = (db.query(models.Household)
            .filter(models.Household.user_id == user_id)
            .one_or_none())
    if not h:
        raise HTTPException(status_code=404, detail="Household not found")
    return h
