from pydantic import BaseModel
from typing import List, Optional
from gateway.model_router.router import ModelRouter, GenerateParams

class SuggestRoutineIn(BaseModel):
    age: int
    goal: str  # e.g., "bedtime in 20 minutes"
    steps_max: int = 6

class RoutineStep(BaseModel):
    title: str
    duration_min: Optional[int] = None
    note: Optional[str] = None

class SuggestRoutineOut(BaseModel):
    steps: List[RoutineStep]

async def suggest_routine(inp: SuggestRoutineIn, router: ModelRouter) -> SuggestRoutineOut:
    prompt = f"""
Design a short routine for a child age {inp.age} with goal: "{inp.goal}".
Return {inp.steps_max} concise steps max. Age-appropriate, calming tone. Avoid medical claims.
Respond as numbered bullet points with optional durations.
"""
    out = await router.generate(GenerateParams(prompt=prompt, max_tokens=220, temperature=0.2), phase="synthesis")
    # very light parser: split lines into steps
    lines = [l.strip("- ").strip() for l in out["output_text"].splitlines() if l.strip()]
    steps = []
    for l in lines[:inp.steps_max]:
        steps.append(RoutineStep(title=l))
    return SuggestRoutineOut(steps=steps)
