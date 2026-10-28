"""Source records remain usable without recreating placeholders or dropping extensions."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

from gateway.agents.meal_agent import _catalog, recipe_candidates


def test_plant_based_week_has_distinct_complete_source_recipes():
    hits = [{"meta": {**r, "recipe_id": r["id"]}, "distance": 1} for r in _catalog().values()]
    profile = {"preferences": {"diet": {"diet_style": "vegan"}}}
    for servings in [4, 6]:
        candidates = recipe_candidates(hits, profile, servings)
        assert len(candidates) >= 5
        assert all(len(r.instructions) >= 4 for r in candidates.values())


def test_rebuilding_base_recipes_preserves_additional_collection_records(tmp_path):
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    original = Path(__file__).parents[1] / "scripts" / "_build_recipes.py"
    script = scripts / "_build_recipes.py"
    shutil.copyfile(original, script)
    target = tmp_path / "gateway" / "data" / "recipes_expanded.json"
    target.parent.mkdir(parents=True)
    custom = {"id": "extra-recipe", "title": "Additional recipe", "instructions": ["Preserve this."]}
    target.write_text(json.dumps([custom]))
    subprocess.run([sys.executable, str(script)], check=True, capture_output=True)
    recipes = json.loads(target.read_text())
    assert next(r for r in recipes if r["id"] == "extra-recipe") == custom
    assert len({r["id"] for r in recipes}) == len(recipes)
