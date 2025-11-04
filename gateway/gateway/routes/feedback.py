from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Any, Optional
from gateway.db.session import SessionLocal
from gateway.db.models import Feedback, RunMetric

router = APIRouter(tags=["feedback"])

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()

class FeedbackIn(BaseModel):
    user_id: int
    run_id: Optional[int] = None
    signal: str = Field(pattern="^(up|down|edit)$")
    comment: Optional[str] = None
    payload: Optional[dict[str, Any]] = None

class FeedbackOut(BaseModel):
    id: int
    user_id: int
    run_id: Optional[int]
    signal: str
    comment: Optional[str]
    payload: Optional[dict[str, Any]]

    class Config:
        from_attributes = True

@router.post("/feedback", response_model=FeedbackOut)
def submit_feedback(inp: FeedbackIn, db: Session = Depends(get_db)):
    fb = Feedback(user_id=inp.user_id, run_id=inp.run_id, signal=inp.signal, comment=inp.comment, payload=inp.payload)
    db.add(fb); db.commit(); db.refresh(fb)
    return fb
