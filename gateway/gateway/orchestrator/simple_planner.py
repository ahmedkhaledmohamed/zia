import asyncio, json
from typing import AsyncIterator, Dict, Any, List
from datetime import datetime

from gateway.model_router.router import ModelRouter, GenerateParams
from gateway.tools.recipes import fetch_recipes, FetchRecipesIn
from gateway.tools.groceries import consolidate_groceries, ConsolidateGroceriesIn
from gateway.tools.chores import schedule_chores, ScheduleChoresIn, Weekday
from gateway.tools.routines import suggest_routine, SuggestRoutineIn

# ----- MEALS -----
async def plan_meals_stream(goal: str, context: Dict[str, Any], router: ModelRouter) -> AsyncIterator[str]:
    plan_prompt = f"""
You are a meal planner for a family. Context: {json.dumps(context.get('profile',{}))}
User goal: {goal}
Return a short search query string only, suitable for recipe retrieval (e.g., "kid friendly dinners no nuts").
"""
    yield json.dumps({"event":"token","data":"Planning meals..."})
    q = (await router.generate(GenerateParams(prompt=plan_prompt, max_tokens=32, temperature=0.1, budget_cents=5), phase="planning"))["output_text"].strip()

    yield json.dumps({"event":"tool_call","data":{"name":"fetch_recipes","args":{"query": q, "k": 8}}})
    recs = await fetch_recipes(FetchRecipesIn(query=q, dietary=context.get("profile",{}).get("allergies", []), k=8), router)
    yield json.dumps({"event":"tool_result","data":{"name":"fetch_recipes","count": len(recs.recipes)}})

    ingredients: List[str] = []
    for r in recs.recipes:
        ingredients.extend(r.ingredients)
    yield json.dumps({"event":"tool_call","data":{"name":"consolidate_groceries","args":{"ingredients":"<list>"}}})
    groc = consolidate_groceries(ConsolidateGroceriesIn(ingredients=ingredients))
    yield json.dumps({"event":"tool_result","data":{"name":"consolidate_groceries","aisles": list(groc.aisles.keys())}})

    synth_prompt = f"Create a concise weekly meal outline using these recipe titles: {[r.title for r in recs.recipes]}. Tone: family-friendly."
    out = (await router.generate(GenerateParams(prompt=synth_prompt, max_tokens=220, temperature=0.3, budget_cents=5), phase="synthesis"))["output_text"]
    final = {"query": q, "plan_text": out, "grocery": groc.model_dump()}
    yield json.dumps({"event":"final","data": final})

# ----- CHORES -----
async def plan_chores_stream(goal: str, context: Dict[str, Any], router: ModelRouter) -> AsyncIterator[str]:
    yield json.dumps({"event":"token","data":"Planning chores..."})
    name = "Daily tidy"
    weekdays = Weekday(mon=True, tue=True, wed=True, thu=True, fri=True, sat=False, sun=False)
    start = datetime.utcnow()
    occ = schedule_chores(ScheduleChoresIn(name=name, start_date=start, hour_local=18, weekdays=weekdays, days=14))
    yield json.dumps({"event":"tool_result","data":{"name":"schedule_chores","count": len(occ.occurrences)}})
    prompt = f"Summarize a 2-week chore plan for the family with {len(occ.occurrences)} events (Daily tidy at 6pm on weekdays)."
    out = (await router.generate(GenerateParams(prompt=prompt, max_tokens=180, temperature=0.2, budget_cents=4), phase="synthesis"))["output_text"]
    final = {"summary": out, "occurrences": [{"name": o.name, "at": o.at.isoformat()} for o in occ.occurrences]}
    yield json.dumps({"event":"final","data": final})

# ----- ROUTINES -----
async def plan_routines_stream(goal: str, context: Dict[str, Any], router: ModelRouter) -> AsyncIterator[str]:
    yield json.dumps({"event":"token","data":"Designing routine..."})
    ages = context.get("profile",{}).get("kidsAges", [4])
    age = ages[0] if ages else 4
    out = await suggest_routine(SuggestRoutineIn(age=age, goal=goal, steps_max=6), router)
    final = {"age": age, "steps": [s.model_dump() for s in out.steps]}
    yield json.dumps({"event":"final","data": final})
