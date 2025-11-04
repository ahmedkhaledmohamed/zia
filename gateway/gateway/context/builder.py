from sqlalchemy.orm import Session
from typing import Any, Dict
from gateway.db import models

def build_context(db: Session, user_id: int, domains: list[str] | None = None) -> Dict[str, Any]:
    """
    Merge structured profile (household prefs, pantry later) with recent accepted runs (later).
    This is step-2 minimal: only household prefs.
    """
    h = (db.query(models.Household)
            .filter(models.Household.user_id == user_id)
            .one_or_none())
    context: Dict[str, Any] = {"user_id": user_id, "profile": {}, "domains": domains or []}
    if h:
        context["profile"] = h.prefs or {}
    return context
