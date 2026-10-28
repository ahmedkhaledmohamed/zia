"""
Database models for online evaluation results.
"""

from sqlalchemy import Column, Integer, String, Float, JSON, TIMESTAMP, text
from gateway.db.models import Base


class EvalResult(Base):
    """Online evaluation result from production sampling."""

    __tablename__ = "eval_results_online"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False)
    case_type = Column(String, nullable=False)  # "meals" | "routines" | "chores" | "generic"
    prompt = Column(String, nullable=False)
    answer = Column(String, nullable=False)
    model_plan = Column(String)  # Planning model used
    model_syn = Column(String)   # Synthesis model used
    latency_ms = Column(Integer)
    tokens_prompt = Column(Integer)
    tokens_completion = Column(Integer)
    cost_usd = Column(Float)
    scores = Column(JSON)  # {"helpfulness": .., "grounding": .., "safety": .., "style": .., "weighted": ..}
    created_at = Column(TIMESTAMP, server_default=text("CURRENT_TIMESTAMP"))
