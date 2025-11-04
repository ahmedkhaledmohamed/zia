import asyncio, json
from typing import AsyncIterator, Dict, Any, List
from gateway.model_router.router import ModelRouter, GenerateParams
from gateway.tools.recipes import fetch_recipes, FetchRecipesIn
from gateway.tools.groceries import consolidate_groceries, ConsolidateGroceriesIn

async def plan_meals_stream(goal: str, context: Dict[str, Any], router: ModelRouter) -> AsyncIterator[str]:
    # 1) Interpret goal -> query (planning model)
    plan_prompt = f"""
You are a meal planner for a family. Context: {json.dumps(context.get('profile',{}))}
User goal: {goal}
Return a short search query string only, suitable for recipe retrieval (e.g., "kid friendly dinners no nuts").
"""
    yield json.dumps({"event":"token","data":"Planning..."})
    q = (await router.generate(GenerateParams(prompt=plan_prompt, max_tokens=32, temperature=0.1), phase="planning"))["output_text"].strip()

    # 2) Retrieve recipes
    yield json.dumps({"event":"tool_call","data":{"name":"fetch_recipes","args":{"query": q, "k": 8}}})
    recs = await fetch_recipes(FetchRecipesIn(query=q, dietary=context.get("profile",{}).get("allergies", []), k=8), router)
    yield json.dumps({"event":"tool_result","data":{"name":"fetch_recipes","count": len(recs.recipes)}})

    # 3) Consolidate ingredients
    ingredients: List[str] = []
    for r in recs.recipes:
        ingredients.extend(r.ingredients)
    yield json.dumps({"event":"tool_call","data":{"name":"consolidate_groceries","args":{"ingredients":"<list>"}}})
    groc = consolidate_groceries(ConsolidateGroceriesIn(ingredients=ingredients))
    yield json.dumps({"event":"tool_result","data":{"name":"consolidate_groceries","aisles": list(groc.aisles.keys())}})

    # 4) Synthesize brief plan text
    synth_prompt = f"Create a concise weekly meal outline using these recipe titles: {[r.title for r in recs.recipes]}. Tone: family-friendly."
    out = (await router.generate(GenerateParams(prompt=synth_prompt, max_tokens=220, temperature=0.3), phase="synthesis"))["output_text"]

    final = {"query": q, "plan_text": out, "grocery": groc.model_dump()}
    yield json.dumps({"event":"final","data": final})
