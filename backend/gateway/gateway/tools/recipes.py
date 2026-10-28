from pydantic import BaseModel
from typing import List
from gateway.model_router.router import ModelRouter
from gateway.rag.retrieve import search_recipes
from gateway.observability.spans import aspan

class FetchRecipesIn(BaseModel):
    query: str
    dietary: List[str] = []
    k: int = 8

class Recipe(BaseModel):
    id: str
    title: str
    ingredients: List[str]
    tags: List[str] = []

class FetchRecipesOut(BaseModel):
    recipes: List[Recipe]

async def fetch_recipes(inp: FetchRecipesIn, router: ModelRouter) -> FetchRecipesOut:
    async with aspan("tool.fetch_recipes", k=inp.k, dietary=",".join(inp.dietary)):
        # Embed the query and do vector search
        vec = (await router.embed([inp.query]))[0]
        hits = search_recipes(vec, k=inp.k)
        out: List[Recipe] = []
        for h in hits:
            m = h["meta"]
            # dietary filter (simple)
            if any(d.lower() in " ".join(m.get("tags", [])).lower() for d in inp.dietary) or not inp.dietary:
                out.append(Recipe(id=m["id"], title=m["title"], ingredients=m.get("ingredients", []), tags=m.get("tags", [])))
        return FetchRecipesOut(recipes=out)
