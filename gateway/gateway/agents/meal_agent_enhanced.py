"""
Enhanced MealPlannerAgent with Step 38 model routing.

This version uses the enhanced router with:
- Configuration-driven model selection
- Automatic fallback chains
- Provider health tracking
"""
import os
import json
import random
import numpy as np
from datetime import date
from typing import Dict, Any, List

from gateway.agents.base import BaseAgent
from gateway.model_router.enhanced_router import get_enhanced_router, GenerateParams
from gateway.agents.llm_runtime import embed_and_retrieve
from gateway.store.artifacts import list_artifacts
from gateway.tools.groceries import consolidate_groceries, ConsolidateGroceriesIn
from gateway.services.pantry_groceries import compute_missing_items, get_pantry_items_list


class EnhancedMealPlannerAgent(BaseAgent):
    """Enhanced meal planning agent with intelligent model routing."""

    name = "meal_planner"

    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        v1 = np.array(vec1)
        v2 = np.array(vec2)
        return float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2)))

    async def _check_similarity_with_recent(
        self,
        new_text: str,
        recent_texts: List[str],
        router,
    ) -> float:
        """
        Check semantic similarity between new text and recent artifacts.

        Returns:
            Maximum similarity score (0-1) with any recent text.
            Higher score = more similar (less variety).
        """
        if not recent_texts:
            return 0.0

        # Embed all texts together (more efficient than separate calls)
        all_texts = [new_text] + recent_texts
        embeddings = await router.embed(all_texts)

        new_embedding = embeddings[0]
        recent_embeddings = embeddings[1:]

        # Calculate similarity with each recent text
        similarities = [
            self._cosine_similarity(new_embedding, rec_emb)
            for rec_emb in recent_embeddings
        ]

        return max(similarities) if similarities else 0.0

    async def run(
        self,
        user_id: int,
        prompt: str,
        profile: Dict[str, Any],
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Execute meal planning workflow with enhanced routing.

        Steps:
        1. Extract household preferences from profile
        2. Generate search query using enhanced router
        3. Retrieve recipes from RAG
        4. Synthesize natural language meal plan

        Args:
            user_id: User ID
            prompt: Natural language meal planning request
            profile: User profile with household, pantry, preferences
            context: Additional context

        Returns:
            {
                "text": str (meal plan),
                "usage": {...},
                "cost_usd": float,
                "meta": {"recipes": [...], "query": str}
            }
        """
        # Get enhanced router
        router = get_enhanced_router()

        # Step 31: Extract preferences from canonical profile structure
        household = profile.get("household", {})
        pantry = profile.get("pantry", {})
        preferences = profile.get("preferences", {})

        # Extract household details
        adults = household.get("adults", [])
        kids = household.get("kids", [])
        ages = [kid.get("age") for kid in kids if kid.get("age")]

        # Extract restrictions and preferences
        allergies = household.get("allergies", [])
        avoid_ingredients = household.get("avoid_ingredients", [])
        dietary_restrictions = household.get("dietary_restrictions", [])
        diet_style = household.get("diet_style", "")
        cuisines = household.get("cuisines", [])

        # Combine all restrictions for safety
        all_restrictions = list(set(allergies + avoid_ingredients + dietary_restrictions))

        # Get pantry items
        pantry_items = get_pantry_items_list(pantry)

        # Get preferences from memory
        liked_meals = preferences.get("meal_likes", [])
        disliked_meals = preferences.get("meal_dislikes", [])
        preferred_cuisines = preferences.get("preferred_cuisines", cuisines)
        cooking_time = preferences.get("cooking_time_preference", "30-45 minutes")

        # Phase 1: Planning - generate search query using enhanced router
        planning_system = """You are a meal planning assistant. Generate a JSON search query for recipe retrieval.

Output format:
{
    "query": "brief search terms for recipe retrieval",
    "filters": {
        "dietary_restrictions": ["list", "of", "restrictions"],
        "max_time_minutes": 30
    }
}"""

        # Build planning prompt with personalization context
        planning_user = f"""User request: {prompt}

Household info:
- Children: {len(kids)} kids, ages: {ages if ages else "not specified"}
- CRITICAL - Allergies: {allergies if allergies else "none"} (MUST avoid these)
- Avoid ingredients: {avoid_ingredients if avoid_ingredients else "none"}
- Dietary restrictions: {all_restrictions if all_restrictions else "none"}
- Diet style: {diet_style if diet_style else "any"}
- Preferred cuisines: {preferred_cuisines if preferred_cuisines else cuisines if cuisines else "any"}
- Cooking time: {cooking_time}

Pantry items available: {', '.join(pantry_items[:10]) if pantry_items else "none"}

Meal preferences from history:
- Liked meals: {liked_meals[:5] if liked_meals else "none recorded"}
- Disliked meals: {disliked_meals[:5] if disliked_meals else "none recorded"}

Generate a search query that:
1. ALWAYS respects allergies and avoid_ingredients
2. Prefers the user's preferred cuisines and diet style
3. Leans towards liked meals and away from disliked meals
4. Considers pantry items when possible (prefer recipes using what's on hand)"""

        # Use enhanced router for planning
        planning_params = GenerateParams(
            system=planning_system,
            prompt=planning_user,
            max_tokens=300,
            temperature=0.1,  # Low temp for structured output
            budget_cents=10,
        )

        planning_result = await router.generate_with_config(
            agent_name="meal_planner",
            phase="planning",
            params=planning_params,
            profile=profile,
        )

        # Track usage
        total_usage = {
            "input_tokens": planning_result.get("usage", {}).get("input_tokens", 0),
            "output_tokens": planning_result.get("usage", {}).get("output_tokens", 0),
            "total_tokens": planning_result.get("usage", {}).get("total_tokens", 0),
        }
        total_cost = planning_result.get("cost_usd", 0.0)

        # Parse planning output
        try:
            plan = json.loads(planning_result.get("output_text", "{}"))
            search_query = plan.get("query", prompt)
            filters = plan.get("filters", {})
        except json.JSONDecodeError:
            # Fallback if JSON parsing fails
            search_query = prompt
            filters = {"dietary_restrictions": dietary_restrictions}

        # Phase 2: RAG - retrieve recipes with randomization for variety
        k_fetch = int(os.getenv("MEAL_PLAN_RECIPE_FETCH_COUNT", "12"))
        k_sample = int(os.getenv("MEAL_PLAN_RECIPE_SAMPLE_COUNT", "6"))

        all_recipes = await embed_and_retrieve(
            query=search_query,
            k=k_fetch,
            domain="meal_planning",
        )

        # Randomly sample from retrieved recipes for variety
        if len(all_recipes) > k_sample:
            recipes = random.sample(all_recipes, k_sample)
        else:
            recipes = all_recipes

        # Phase 3: Synthesis - generate meal plan with variety checking
        recipe_titles = [r.get("meta", {}).get("title", "Untitled") for r in recipes[:5]]

        # Fetch recent meal plans to ensure variety
        recent_artifacts = list_artifacts(user_id=user_id, artifact_type="meal_plan", limit=5)
        recent_titles = [art["title"] for art in recent_artifacts[:3]]
        recent_texts = [art["payload"].get("plan_text", "") for art in recent_artifacts[:3]]

        # Extract cuisine types from recent plans
        recent_cuisines = []
        for art in recent_artifacts[:3]:
            text_to_check = (art["title"] + " " + art["payload"].get("plan_text", "")).lower()
            for cuisine in ["italian", "mexican", "asian", "chinese", "japanese", "thai", "indian",
                           "mediterranean", "greek", "french", "american", "korean", "vietnamese"]:
                if cuisine in text_to_check:
                    recent_cuisines.append(cuisine)
                    break

        # Suggest alternative cuisines
        all_cuisines = ["Italian", "Mexican", "Asian", "Chinese", "Japanese", "Thai", "Indian",
                       "Mediterranean", "Greek", "Middle Eastern", "Korean", "Vietnamese", "American comfort food"]
        suggested_cuisines = [c for c in all_cuisines if c.lower() not in recent_cuisines]
        cuisine_suggestion = (
            f"Try cuisines like: {', '.join(suggested_cuisines[:5])}"
            if suggested_cuisines else "Mix different international cuisines"
        )

        # Add current date context
        today = date.today().strftime("%B %d, %Y")

        # Build synthesis prompt
        synthesis_system = f"""You're a family meal planning assistant. Today is {today}.

Create meal plans that:
1. Are family-friendly and kid-tested
2. Provide variety (avoid repeating recent plans)
3. Include practical cooking tips
4. Suggest prep shortcuts and batch cooking
5. {cuisine_suggestion} for variety

CRITICAL: ALWAYS respect allergies: {allergies if allergies else "none"}"""

        synthesis_user = f"""Create a weekly meal plan using these recipes: {recipe_titles}

Requirements:
- Children ages: {ages if ages else "no kids"}
- Must avoid: {all_restrictions if all_restrictions else "nothing specific"}
- Preferred cuisines: {preferred_cuisines if preferred_cuisines else "any"}
- Available pantry items: {', '.join(pantry_items[:8]) if pantry_items else "stock up needed"}

Recent meal plans (avoid repeating these):
{recent_titles if recent_titles else "No recent history"}

Create a meal plan that:
1. Uses the recipes provided
2. Is DIFFERENT from recent plans
3. Includes variety tips and substitutions
4. Suggests which pantry items to use
5. Notes any ingredients you'll need to buy"""

        # Use enhanced router for synthesis
        synthesis_params = GenerateParams(
            system=synthesis_system,
            prompt=synthesis_user,
            max_tokens=800,
            temperature=0.7,  # Higher temp for variety
            budget_cents=10,
        )

        synthesis_result = await router.generate_with_config(
            agent_name="meal_planner",
            phase="synthesis",
            params=synthesis_params,
            profile=profile,
        )

        plan_text = synthesis_result.get("output_text", "")

        # Update usage tracking
        total_usage["input_tokens"] += synthesis_result.get("usage", {}).get("input_tokens", 0)
        total_usage["output_tokens"] += synthesis_result.get("usage", {}).get("output_tokens", 0)
        total_usage["total_tokens"] += synthesis_result.get("usage", {}).get("total_tokens", 0)
        total_cost += synthesis_result.get("cost_usd", 0.0)

        # Check similarity with recent plans
        if recent_texts:
            similarity = await self._check_similarity_with_recent(
                plan_text, recent_texts, router
            )

            # If too similar (>0.85), add variety note
            if similarity > 0.85:
                plan_text += f"\n\nNote: This plan is similar to recent ones. {cuisine_suggestion}!"

            # Record quality feedback
            quality_score = max(0.3, 1.0 - similarity)  # Higher variety = higher quality
            router.record_quality_feedback(
                model_spec=synthesis_result.get("_routing_metadata", {}).get("model_used", "unknown"),
                quality_score=quality_score,
                agent_name="meal_planner",
                phase="synthesis",
            )

        # Phase 4: Generate consolidated grocery list
        all_ingredients = []
        for r in recipes:
            meta = r.get("meta", {})
            all_ingredients.extend(meta.get("ingredients", []))

        grocery_consolidation = await consolidate_groceries(
            ConsolidateGroceriesIn(ingredients=all_ingredients)
        )

        # Compute missing items (pantry-aware)
        grocery_dict = grocery_consolidation.dict()
        missing_grocery = compute_missing_items(pantry, grocery_dict)

        # Prepare metadata
        meta = {
            "recipes": [r.get("meta", {}) for r in recipes],
            "query": search_query,
            "grocery": grocery_dict,
            "missing_grocery": missing_grocery,
            "similarity_score": similarity if recent_texts else 0.0,
            "routing": {
                "planning": planning_result.get("_routing_metadata", {}),
                "synthesis": synthesis_result.get("_routing_metadata", {}),
            },
        }

        return {
            "text": plan_text,
            "usage": total_usage,
            "cost_usd": total_cost,
            "meta": meta,
        }