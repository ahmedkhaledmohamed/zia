from pydantic import BaseModel
from typing import List, Dict
from collections import defaultdict

class GroceryItem(BaseModel):
    name: str
    qty: float | None = None
    unit: str | None = None
    aisle: str | None = None

class ConsolidateGroceriesIn(BaseModel):
    ingredients: List[str]

class ConsolidateGroceriesOut(BaseModel):
    aisles: Dict[str, List[GroceryItem]]

def _normalize(name: str) -> str:
    return name.strip().lower()

def _guess_aisle(name: str) -> str:
    nm = name.lower()
    if any(x in nm for x in ["lettuce","tomato","broccoli","pepper","banana","lemon","potato"]): return "produce"
    if any(x in nm for x in ["milk","yogurt","cheddar","parmesan"]): return "dairy"
    if any(x in nm for x in ["chicken","turkey","salmon"]): return "meat"
    if any(x in nm for x in ["bread","tortilla"]): return "bakery"
    return "pantry"

def consolidate_groceries(inp: ConsolidateGroceriesIn) -> ConsolidateGroceriesOut:
    bucket = defaultdict(list)
    seen: dict[str, GroceryItem] = {}
    for raw in inp.ingredients:
        base = _normalize(raw)
        aisle = _guess_aisle(base)
        if base in seen:
            continue
        item = GroceryItem(name=base, aisle=aisle)
        seen[base] = item
    for it in seen.values():
        bucket[it.aisle or "pantry"].append(it)
    return ConsolidateGroceriesOut(aisles=bucket)
