"""
MealPlannerAgent - handles meal planning requests.

Uses a two-phase approach:
1. Planning: Generate a structured search query
2. RAG: Retrieve relevant recipes from knowledge base
3. Synthesis: Generate a natural language meal plan with variety checking
"""
import os
import json
import random
import numpy as np
from datetime import date
from typing import Dict, Any, List, AsyncGenerator, Tuple, Optional

from gateway.agents.base import BaseAgent
from gateway.agents.llm_runtime import embed_and_retrieve
from gateway.agents.routing import run_planner_routed, run_synthesis_routed, choose_model
from gateway.agents.llm_runtime import stream_llm_chat
from gateway.store.artifacts import list_artifacts
from gateway.model_router import ModelRouter
from gateway.tools.groceries import consolidate_groceries, ConsolidateGroceriesIn
from gateway.services.pantry_groceries import compute_missing_items, get_pantry_items_list
from gateway.services.time_context import build_time_hints_for_meals
from gateway.services.localization import get_language_instruction
from gateway.services.nutrition_service import estimate_nutrition, compute_summary, nutrition_to_dicts


class MealPlannerAgent(BaseAgent):
    """Agent for meal planning and recipe recommendations."""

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
        router: ModelRouter,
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
        Execute meal planning workflow.

        Steps:
        1. Extract household preferences from profile
        2. Generate search query using planning model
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
        # Step 31: Extract preferences from canonical profile structure
        # Use `or {}` to handle explicit null values in profile
        household = profile.get("household") or {}
        pantry = profile.get("pantry") or {}
        preferences = profile.get("preferences") or {}

        # Extract kids' ages from canonical structure
        kids = household.get("kids") or []
        ages = [k.get("age_years") for k in kids if k.get("age_years") is not None]

        # Extract diet preferences from canonical structure
        diet = preferences.get("diet") or {}
        allergies = diet.get("allergies") or []
        avoid_ingredients = diet.get("avoid_ingredients") or []
        preferred_cuisines = diet.get("preferred_cuisines") or []
        diet_style = diet.get("diet_style") or ""

        # Extract pantry items (Step 37)
        pantry = profile.get("pantry") or {}
        pantry_items = get_pantry_items_list(pantry)

        # Legacy: also check old children structure for dietary restrictions
        children = household.get("children") or []
        dietary_restrictions = []
        for child in children:
            dietary_restrictions.extend(child.get("dietary_restrictions") or [])

        # Combine legacy and new diet preferences
        all_restrictions = list(set(allergies + avoid_ingredients + dietary_restrictions))

        # Legacy preferences
        cuisines = preferences.get("cuisine", preferred_cuisines) if preferred_cuisines else (preferences.get("cuisine") or [])
        cooking_time = preferences.get("cooking_time") or "30min"

        # Step 31: Extract liked/disliked meals from memories
        memories = context.get("memories") or []
        liked_meals = []
        disliked_meals = []
        for mem in memories:
            val = mem.get("value", {})
            if isinstance(val, dict) and val.get("domain") == "meals":
                sentiment = val.get("sentiment", "")
                meal_name = val.get("meal_name", "")
                if sentiment == "like" and meal_name:
                    liked_meals.append(meal_name)
                elif sentiment == "dislike" and meal_name:
                    disliked_meals.append(meal_name)

        # Step 44: Extract time context for time-aware planning
        time_ctx = context.get("time", {})
        temporal_ref = context.get("temporal_reference", {})
        time_hints = build_time_hints_for_meals(time_ctx, temporal_ref)
        time_aware_prompt = "\n".join(time_hints) if time_hints else ""

        # Extract feedback instructions from context (M1.4: feedback loop closing)
        feedback_instructions = ""
        if context.get("feedback_instructions"):
            feedback_instructions = f"\n\nIMPORTANT - User Feedback to Incorporate:\nThe user has given feedback on previous plans. Please adjust accordingly:\n{context['feedback_instructions']}"

        # M2.3: Leftover intent detection and custom plan duration
        is_leftover = context.get("is_leftover_intent", False)
        plan_duration = context.get("plan_duration", 7)

        # M2.3: Leftover planner — skip RAG, use custom prompt
        if is_leftover:
            lang_instruction = get_language_instruction(context)
            leftover_system = f"""You are a helpful meal planning assistant specializing in reducing food waste.
The user wants to use up leftovers or specific ingredients they have on hand.
Create a practical plan that creatively uses the stated ingredients as primary components.

Include:
- Brief encouraging intro about reducing food waste
- 3-5 meal ideas that use the stated ingredients
- Tips for storage and prep

IMPORTANT:
- NEVER include allergies or avoid_ingredients in suggestions
- Consider kids' ages for portion sizes{feedback_instructions}{lang_instruction}"""

            leftover_user = f"""The user wants to use up leftovers. They have: {prompt}

Family context:
- Kids ages: {ages if ages else "not specified"}
- CRITICAL - Allergies to AVOID: {allergies if allergies else "none"}
- Ingredients to avoid: {avoid_ingredients if avoid_ingredients else "none"}
- Diet style: {diet_style if diet_style else "any"}

Generate a creative plan to use these ingredients."""

            synthesis_result = run_synthesis_routed(
                intent="meal_planning",
                user_prompt=leftover_user,
                system=leftover_system,
                user_id=user_id,
                max_tokens=800,
            )

            return {
                "text": synthesis_result["text"],
                "usage": synthesis_result["usage"],
                "cost_usd": synthesis_result["cost_usd"],
                "meta": {
                    "query": "leftover_planner",
                    "filters": {},
                    "recipes": [],
                    "num_recipes_retrieved": 0,
                    "leftover_intent": True,
                    "synthesis_model": synthesis_result.get("meta", {}).get("routed_model"),
                },
            }

        # Phase 1: Planning - generate search query
        planning_system = """You are a meal planning assistant.
Generate a concise search query to find recipes based on the user's request and household preferences.
Consider dietary restrictions, cuisines, and cooking time preferences.

Return ONLY a JSON object with this structure:
{
    "query": "brief search terms for recipe retrieval",
    "filters": {
        "dietary_restrictions": ["list", "of", "restrictions"],
        "max_time_minutes": 30
    }
}"""

        # Step 31 + Step 44: Build planning prompt with personalization and time context
        planning_user = f"""User request: {prompt}

{time_aware_prompt}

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
4. Considers pantry items when possible (prefer recipes using what's on hand)
5. Considers time context (quick meals for dinner time, elaborate for weekends)"""

        planning_result = run_planner_routed(
            intent="meal_planning",
            user_prompt=planning_user,
            system=planning_system,
            user_id=user_id,
            max_tokens=300,
        )

        # Parse planning output
        try:
            plan = json.loads(planning_result["text"])
            if not isinstance(plan, dict):
                raise ValueError("LLM returned non-dict JSON (e.g., null)")
            search_query = plan.get("query", prompt)
            filters = plan.get("filters", {})
        except (json.JSONDecodeError, ValueError, AttributeError):
            # Fallback if JSON parsing fails or returns non-dict
            search_query = prompt
            filters = {"dietary_restrictions": dietary_restrictions}

        # Phase 2: RAG - retrieve recipes with randomization for variety
        # Fetch more recipes than needed, then randomly sample
        k_fetch = int(os.getenv("MEAL_PLAN_RECIPE_FETCH_COUNT", "12"))
        k_sample = int(os.getenv("MEAL_PLAN_RECIPE_SAMPLE_COUNT", "6"))

        all_recipes = await embed_and_retrieve(
            query=search_query,
            k=k_fetch,
            domain="meal_planning",
        )

        # Sort by distance (ascending = most similar first), take top 8,
        # then randomly sample k_sample from those to maintain variety
        # with a quality floor.
        all_recipes.sort(key=lambda r: r.get("distance", 1.0))
        top_quality = all_recipes[:8]
        if len(top_quality) > k_sample:
            recipes = random.sample(top_quality, k_sample)
        else:
            recipes = top_quality

        # Phase 3: Synthesis - generate meal plan with variety checking
        recipe_titles = [r.get("meta", {}).get("title", "Untitled") for r in recipes[:5]]

        # Fetch recent meal plans to ensure variety
        recent_artifacts = list_artifacts(user_id=user_id, artifact_type="meal_plan", limit=5)
        recent_titles = [art["title"] for art in recent_artifacts[:3]]  # Last 3 plans
        recent_texts = [art["payload"].get("plan_text", "") for art in recent_artifacts[:3]]

        # Extract cuisine types from recent plans to suggest alternatives
        recent_cuisines = []
        for art in recent_artifacts[:3]:
            # Simple heuristic: look for common cuisine keywords in titles/text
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
        if suggested_cuisines:
            cuisine_suggestion = f"Try cuisines like: {', '.join(suggested_cuisines[:5])}"
        else:
            cuisine_suggestion = "Mix different international cuisines"

        # Add current date context
        today = date.today().strftime("%B %d, %Y")  # e.g., "January 20, 2025"

        # Similarity threshold (cosine similarity 0-1)
        # 0.85+ = very similar, 0.70-0.85 = somewhat similar, <0.70 = different
        SIMILARITY_THRESHOLD = float(os.getenv("MEAL_PLAN_SIMILARITY_THRESHOLD", "0.75"))
        MAX_RETRIES = 2

        synthesis_result = None
        similarity_score = 1.0  # Start with max similarity

        for attempt in range(MAX_RETRIES + 1):
            # Adjust variety emphasis based on attempt
            if attempt == 0:
                variety_emphasis = f"Make sure this meal plan is fresh and different from the user's recent saved plans. {cuisine_suggestion}."
            elif attempt == 1:
                variety_emphasis = f"CRITICAL: The previous suggestion was too similar. Generate a COMPLETELY DIFFERENT meal plan. {cuisine_suggestion}. Use different proteins (if recent used chicken, try fish/beef/vegetarian), different cooking methods (if recent were stir-fry, try roasting/grilling/slow-cooking), and different flavor profiles (sweet vs savory, spicy vs mild)."
            else:
                variety_emphasis = f"URGENT: Generate a RADICALLY DIFFERENT meal plan. {cuisine_suggestion}. Avoid ALL ingredients and dishes from recent plans. If recent plans featured pasta, rice, or noodles, try grain bowls or bread-based meals. If recent were hot meals, include cold/room-temp options. Maximum creativity required!"

            # M2.3: Adjust plan scope based on duration
            duration_instruction = ""
            if plan_duration != 7:
                duration_instruction = f"\nCreate a {plan_duration}-day meal plan (not the default 7 days)."

            lang_instruction = get_language_instruction(context)
            synthesis_system = f"""You are a helpful meal planning assistant.
Create a concise, family-friendly meal plan based on the retrieved recipes.{duration_instruction}
Include:
- Brief introduction
- 3-5 meal suggestions with descriptions
- Tips for preparation or customization

Keep it warm, practical, and encouraging.
IMPORTANT: {variety_emphasis}{lang_instruction}"""

            # Build variety instruction with increasing strength
            variety_note = ""
            if recent_titles:
                if attempt == 0:
                    variety_note = f"\n\nThe user recently saved these meal plans:\n{', '.join(recent_titles)}\n\nMake this meal plan DIFFERENT and fresh - suggest new dishes, different cuisines, or varied cooking methods.\n{cuisine_suggestion}."
                else:
                    variety_note = f"\n\n⚠️ VARIETY REQUIREMENT (Attempt {attempt + 1}):\nRecent plans: {', '.join(recent_titles)}\n\nYou MUST generate something completely different.\n{cuisine_suggestion}.\n\nChange the cuisine type, protein sources, and cooking methods. Avoid ANY overlap with the recent plans. Be creative and diverse!"

            # Step 31 + Step 44: Build synthesis prompt with full personalization and time context
            time_of_day = time_ctx.get("time_of_day", {})
            season = time_ctx.get("season", {})
            day_type = time_ctx.get("day_type", {})

            # M4.1: Build family knowledge note
            kg_note = ""
            if context.get("family_knowledge"):
                kg_note = f"\nFAMILY KNOWLEDGE (use this to personalize):\n{context['family_knowledge']}\n"

            # M4.3: Build cross-domain context note
            cd_note = ""
            cd = context.get("cross_domain", {})
            if cd.get("cross_domain_prompt"):
                cd_note = f"\nCROSS-DOMAIN CONTEXT (other family activities that affect meals):\n{cd['cross_domain_prompt']}\n"

            synthesis_user = f"""Today's date: {today}
Current time: {time_of_day.get('label', '')} ({time_of_day.get('description', '')})
Day type: {day_type.get('day_label', '')}
Season: {season.get('season', '').capitalize()} - foods in season: {', '.join(season.get('foods_in_season', [])[:4])}

{time_aware_prompt}

User request: {prompt}

Retrieved recipes:
{", ".join(recipe_titles)}

Family context:
- Kids ages: {ages if ages else "not specified"}
- CRITICAL - Allergies to AVOID: {allergies if allergies else "none"}
- Ingredients to avoid: {avoid_ingredients if avoid_ingredients else "none"}
- Diet style: {diet_style if diet_style else "any"}
- Preferred cuisines: {preferred_cuisines if preferred_cuisines else "any"}

Meal preferences:
- Previously liked: {liked_meals[:3] if liked_meals else "none"}
- Previously disliked: {disliked_meals[:3] if disliked_meals else "none"}

IMPORTANT:
1. NEVER include allergies or avoid_ingredients in suggestions
2. Prefer liked meals and avoid disliked meals
3. Consider kids' ages for portion sizes and complexity
4. Adapt suggestions based on time context (quick meals for dinner time, elaborate for weekends){variety_note}{feedback_instructions}
{kg_note}{cd_note}
Create a helpful meal plan response."""

            # M2.3: Increase max_tokens for longer plans
            synth_max_tokens = 1200 if plan_duration > 7 else 800

            synthesis_result = run_synthesis_routed(
                intent="meal_planning",
                user_prompt=synthesis_user,
                system=synthesis_system,
                user_id=user_id,
                max_tokens=synth_max_tokens,
            )

            # Check similarity with recent artifacts
            if recent_texts:
                router = ModelRouter()
                similarity_score = await self._check_similarity_with_recent(
                    synthesis_result["text"],
                    recent_texts,
                    router,
                )

                # If sufficiently different, we're done
                if similarity_score < SIMILARITY_THRESHOLD:
                    break
                # Otherwise, retry with stronger variety prompt
            else:
                # No recent artifacts to compare, accept result
                break

        # Combine usage and cost
        total_usage = {
            "input_tokens": planning_result["usage"]["input_tokens"] + synthesis_result["usage"]["input_tokens"],
            "output_tokens": planning_result["usage"]["output_tokens"] + synthesis_result["usage"]["output_tokens"],
            "total_tokens": planning_result["usage"]["total_tokens"] + synthesis_result["usage"]["total_tokens"],
        }

        total_cost = planning_result["cost_usd"] + synthesis_result["cost_usd"]

        # Aggregate routing/cache metadata
        planning_meta = planning_result.get("meta", {})
        synthesis_meta = synthesis_result.get("meta", {})

        # Generate grocery list from retrieved recipes
        all_ingredients = []
        for recipe in recipes:
            # Extract ingredients from recipe metadata
            recipe_meta = recipe.get("meta", {})
            ingredients = recipe_meta.get("ingredients", [])
            all_ingredients.extend(ingredients)

        # Consolidate ingredients by aisle
        grocery_result = None
        missing_grocery = None
        if all_ingredients:
            grocery_out = consolidate_groceries(ConsolidateGroceriesIn(ingredients=all_ingredients))
            # Convert to serializable format for API response
            grocery_result = {
                "aisles": {
                    aisle: [item.name for item in items]
                    for aisle, items in grocery_out.aisles.items()
                }
            }

            # Step 37: Compute missing items based on pantry
            if pantry and pantry.get("items"):
                missing_grocery = compute_missing_items(pantry, grocery_result)

        # M4.5: Estimate nutrition for generated meal plan
        nutrition_data = None
        nutrition_summary = None
        try:
            nutrition_list = estimate_nutrition(synthesis_result["text"], user_id)
            if nutrition_list:
                dietary_goals = context.get("profile", {}).get("preferences", {}).get("dietary_goals", [])
                nutrition_data = nutrition_to_dicts(nutrition_list)
                nutrition_summary = compute_summary(nutrition_list, dietary_goals, synthesis_result["text"])
        except Exception:
            pass  # Don't fail meal plan if nutrition estimation fails

        # Allergen post-processing safety net: warn if any known allergen
        # keyword appears in the generated text despite prompt instructions.
        response_text = synthesis_result["text"]
        _all_allergies = list(allergies)
        if not _all_allergies:
            for kid in kids:
                _all_allergies.extend(kid.get("dietary_restrictions") or [])
        if _all_allergies and response_text:
            for allergen in _all_allergies:
                if allergen.lower() in response_text.lower():
                    response_text += (
                        f"\n\n\u26a0\ufe0f Please double-check: '{allergen}' may appear "
                        "in the suggestions above. Always verify all ingredients for safety."
                    )
                    break

        return {
            "text": response_text,
            "usage": total_usage,
            "cost_usd": total_cost,
            "meta": {
                "query": search_query,
                "filters": filters,
                "recipes": recipe_titles,
                "num_recipes_retrieved": len(recipes),
                "planning_model": planning_meta.get("routed_model"),
                "planning_cache_hit": planning_meta.get("cache_hit", False),
                "synthesis_model": synthesis_meta.get("routed_model"),
                "synthesis_cache_hit": synthesis_meta.get("cache_hit", False),
                "similarity_score": round(similarity_score, 3),
                "similarity_threshold": SIMILARITY_THRESHOLD,
                "num_variety_attempts": attempt + 1,
                "grocery": grocery_result,  # Add grocery list to meta
                "missing_grocery": missing_grocery,  # Step 37: Add pantry-filtered grocery list
                "nutrition": nutrition_data,  # M4.5: Per-meal nutrition estimates
                "nutrition_summary": nutrition_summary,  # M4.5: Aggregated nutrition summary
            },
        }

    async def run_streaming(
        self,
        user_id: int,
        prompt: str,
        profile: Dict[str, Any],
        context: Dict[str, Any],
    ) -> AsyncGenerator[Tuple[str, Optional[Dict[str, Any]]], None]:
        """
        Execute streaming meal planning workflow.

        Yields tokens as they're generated for real-time streaming to client.
        Planning and RAG phases are non-streaming, only synthesis streams.

        Yields:
            Tuple of (token_text, final_result_or_none)
            - During streaming: (token, None)
            - At end: ("", {text, usage, cost_usd, meta})
        """
        # Extract preferences from profile (same as run())
        household = profile.get("household") or {}
        pantry = profile.get("pantry") or {}
        preferences = profile.get("preferences") or {}

        kids = household.get("kids") or []
        ages = [k.get("age_years") for k in kids if k.get("age_years") is not None]

        diet = preferences.get("diet") or {}
        allergies = diet.get("allergies") or []
        avoid_ingredients = diet.get("avoid_ingredients") or []
        preferred_cuisines = diet.get("preferred_cuisines") or []
        diet_style = diet.get("diet_style") or ""

        pantry_items = get_pantry_items_list(pantry)

        children = household.get("children") or []
        dietary_restrictions = []
        for child in children:
            dietary_restrictions.extend(child.get("dietary_restrictions") or [])

        all_restrictions = list(set(allergies + avoid_ingredients + dietary_restrictions))
        cuisines = preferences.get("cuisine", preferred_cuisines) if preferred_cuisines else (preferences.get("cuisine") or [])
        cooking_time = preferences.get("cooking_time") or "30min"

        memories = context.get("memories") or []
        liked_meals = []
        disliked_meals = []
        for mem in memories:
            val = mem.get("value", {})
            if isinstance(val, dict) and val.get("domain") == "meals":
                sentiment = val.get("sentiment", "")
                meal_name = val.get("meal_name", "")
                if sentiment == "like" and meal_name:
                    liked_meals.append(meal_name)
                elif sentiment == "dislike" and meal_name:
                    disliked_meals.append(meal_name)

        # Step 44: Extract time context for time-aware planning (streaming)
        time_ctx = context.get("time", {})
        temporal_ref = context.get("temporal_reference", {})
        time_hints = build_time_hints_for_meals(time_ctx, temporal_ref)
        time_aware_prompt = "\n".join(time_hints) if time_hints else ""

        # Extract feedback instructions from context (M1.4: feedback loop closing)
        feedback_instructions = ""
        if context.get("feedback_instructions"):
            feedback_instructions = f"\n\nIMPORTANT - User Feedback to Incorporate:\nThe user has given feedback on previous plans. Please adjust accordingly:\n{context['feedback_instructions']}"

        # M2.3: Leftover intent and custom plan duration (streaming)
        is_leftover = context.get("is_leftover_intent", False)
        plan_duration = context.get("plan_duration", 7)

        if is_leftover:
            lang_instruction = get_language_instruction(context)
            leftover_system = f"""You are a helpful meal planning assistant specializing in reducing food waste.
The user wants to use up leftovers or specific ingredients they have on hand.
Create a practical plan that creatively uses the stated ingredients as primary components.

Include:
- Brief encouraging intro about reducing food waste
- 3-5 meal ideas that use the stated ingredients
- Tips for storage and prep

IMPORTANT:
- NEVER include allergies or avoid_ingredients in suggestions
- Consider kids' ages for portion sizes{feedback_instructions}{lang_instruction}"""

            leftover_user = f"""The user wants to use up leftovers. They have: {prompt}

Family context:
- Kids ages: {ages if ages else "not specified"}
- CRITICAL - Allergies to AVOID: {allergies if allergies else "none"}
- Ingredients to avoid: {avoid_ingredients if avoid_ingredients else "none"}
- Diet style: {diet_style if diet_style else "any"}

Generate a creative plan to use these ingredients."""

            messages = [
                {"role": "system", "content": leftover_system},
                {"role": "user", "content": leftover_user},
            ]
            model = choose_model("synthesis", "meal_planning", leftover_user)

            full_text = ""
            usage_data = None
            async for token, usage in stream_llm_chat(model, messages, max_tokens=800, temperature=0.7):
                if token:
                    full_text += token
                    yield (token, None)
                if usage:
                    usage_data = usage

            yield ("", {
                "text": full_text,
                "usage": usage_data or {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0},
                "cost_usd": (usage_data or {}).get("cost_usd", 0.0),
                "meta": {
                    "query": "leftover_planner",
                    "filters": {},
                    "recipes": [],
                    "num_recipes_retrieved": 0,
                    "leftover_intent": True,
                    "synthesis_model": model,
                    "streaming": True,
                },
            })
            return

        # Phase 1: Planning (non-streaming)
        planning_system = """You are a meal planning assistant.
Generate a concise search query to find recipes based on the user's request and household preferences.
Consider dietary restrictions, cuisines, and cooking time preferences.

Return ONLY a JSON object with this structure:
{
    "query": "brief search terms for recipe retrieval",
    "filters": {
        "dietary_restrictions": ["list", "of", "restrictions"],
        "max_time_minutes": 30
    }
}"""

        planning_user = f"""User request: {prompt}

{time_aware_prompt}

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
4. Considers pantry items when possible (prefer recipes using what's on hand)
5. Considers time context (quick meals for dinner time, elaborate for weekends)"""

        planning_result = run_planner_routed(
            intent="meal_planning",
            user_prompt=planning_user,
            system=planning_system,
            user_id=user_id,
            max_tokens=300,
        )

        try:
            plan = json.loads(planning_result["text"])
            if not isinstance(plan, dict):
                raise ValueError("LLM returned non-dict JSON")
            search_query = plan.get("query", prompt)
            filters = plan.get("filters", {})
        except (json.JSONDecodeError, ValueError, AttributeError):
            search_query = prompt
            filters = {"dietary_restrictions": dietary_restrictions}

        # Phase 2: RAG (non-streaming)
        k_fetch = int(os.getenv("MEAL_PLAN_RECIPE_FETCH_COUNT", "12"))
        k_sample = int(os.getenv("MEAL_PLAN_RECIPE_SAMPLE_COUNT", "6"))

        all_recipes = await embed_and_retrieve(
            query=search_query,
            k=k_fetch,
            domain="meal_planning",
        )

        if len(all_recipes) > k_sample:
            recipes = random.sample(all_recipes, k_sample)
        else:
            recipes = all_recipes

        recipe_titles = [r.get("meta", {}).get("title", "Untitled") for r in recipes[:5]]

        # Fetch recent meal plans for variety
        recent_artifacts = list_artifacts(user_id=user_id, artifact_type="meal_plan", limit=5)
        recent_titles = [art["title"] for art in recent_artifacts[:3]]

        today = date.today().strftime("%B %d, %Y")

        # Build synthesis prompt
        variety_note = ""
        if recent_titles:
            variety_note = f"\n\nThe user recently saved these meal plans:\n{', '.join(recent_titles)}\n\nMake this meal plan DIFFERENT and fresh - suggest new dishes, different cuisines, or varied cooking methods."

        # M2.3: Adjust plan scope based on duration
        duration_instruction = ""
        if plan_duration != 7:
            duration_instruction = f"\nCreate a {plan_duration}-day meal plan (not the default 7 days)."

        lang_instruction = get_language_instruction(context)
        synthesis_system = f"""You are a helpful meal planning assistant.
Create a concise, family-friendly meal plan based on the retrieved recipes.{duration_instruction}
Include:
- Brief introduction
- 3-5 meal suggestions with descriptions
- Tips for preparation or customization

Keep it warm, practical, and encouraging.
IMPORTANT: Make sure this meal plan is fresh and different from the user's recent saved plans.{lang_instruction}"""

        # Step 44: Add time context to streaming synthesis
        time_of_day = time_ctx.get("time_of_day", {})
        season = time_ctx.get("season", {})
        day_type = time_ctx.get("day_type", {})

        # M4.1: Build family knowledge note
        kg_note = ""
        if context.get("family_knowledge"):
            kg_note = f"\nFAMILY KNOWLEDGE (use this to personalize):\n{context['family_knowledge']}\n"

        # M4.3: Build cross-domain context note
        cd_note = ""
        _cd = context.get("cross_domain", {})
        if _cd.get("cross_domain_prompt"):
            cd_note = f"\nCROSS-DOMAIN CONTEXT (other family activities that affect meals):\n{_cd['cross_domain_prompt']}\n"

        synthesis_user = f"""Today's date: {today}
Current time: {time_of_day.get('label', '')} ({time_of_day.get('description', '')})
Day type: {day_type.get('day_label', '')}
Season: {season.get('season', '').capitalize()} - foods in season: {', '.join(season.get('foods_in_season', [])[:4])}

{time_aware_prompt}

User request: {prompt}

Retrieved recipes:
{", ".join(recipe_titles)}

Family context:
- Kids ages: {ages if ages else "not specified"}
- CRITICAL - Allergies to AVOID: {allergies if allergies else "none"}
- Ingredients to avoid: {avoid_ingredients if avoid_ingredients else "none"}
- Diet style: {diet_style if diet_style else "any"}
- Preferred cuisines: {preferred_cuisines if preferred_cuisines else "any"}

Meal preferences:
- Previously liked: {liked_meals[:3] if liked_meals else "none"}
- Previously disliked: {disliked_meals[:3] if disliked_meals else "none"}

IMPORTANT:
1. NEVER include allergies or avoid_ingredients in suggestions
2. Prefer liked meals and avoid disliked meals
3. Consider kids' ages for portion sizes and complexity
4. Adapt suggestions based on time context (quick meals for dinner time, elaborate for weekends){variety_note}{feedback_instructions}
{kg_note}{cd_note}
Create a helpful meal plan response."""

        messages = [
            {"role": "system", "content": synthesis_system},
            {"role": "user", "content": synthesis_user},
        ]

        model = choose_model("synthesis", "meal_planning", synthesis_user)

        # Phase 3: Streaming synthesis
        full_text = ""
        usage_data = None

        # M2.3: Increase max_tokens for longer plans
        synth_max_tokens = 1200 if plan_duration > 7 else 800

        async for token, usage in stream_llm_chat(model, messages, max_tokens=synth_max_tokens, temperature=0.7):
            if token:
                full_text += token
                yield (token, None)
            if usage:
                usage_data = usage

        # Calculate totals
        planning_usage = planning_result["usage"]
        synth_usage = usage_data or {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}

        total_usage = {
            "input_tokens": planning_usage["input_tokens"] + synth_usage.get("input_tokens", 0),
            "output_tokens": planning_usage["output_tokens"] + synth_usage.get("output_tokens", 0),
            "total_tokens": planning_usage["total_tokens"] + synth_usage.get("total_tokens", 0),
        }

        total_cost = planning_result["cost_usd"] + (synth_usage.get("cost_usd", 0.0) if usage_data else 0.0)

        # Generate grocery list
        all_ingredients = []
        for recipe in recipes:
            recipe_meta = recipe.get("meta", {})
            ingredients = recipe_meta.get("ingredients", [])
            all_ingredients.extend(ingredients)

        grocery_result = None
        missing_grocery = None
        if all_ingredients:
            grocery_out = consolidate_groceries(ConsolidateGroceriesIn(ingredients=all_ingredients))
            grocery_result = {
                "aisles": {
                    aisle: [item.name for item in items]
                    for aisle, items in grocery_out.aisles.items()
                }
            }
            if pantry and pantry.get("items"):
                missing_grocery = compute_missing_items(pantry, grocery_result)

        # M4.5: Estimate nutrition for generated meal plan
        nutrition_data = None
        nutrition_summary = None
        try:
            nutrition_list = estimate_nutrition(full_text, user_id)
            if nutrition_list:
                dietary_goals = context.get("profile", {}).get("preferences", {}).get("dietary_goals", [])
                nutrition_data = nutrition_to_dicts(nutrition_list)
                nutrition_summary = compute_summary(nutrition_list, dietary_goals, full_text)
        except Exception:
            pass  # Don't fail meal plan if nutrition estimation fails

        # Allergen post-processing safety net (streaming)
        _all_allergies_s = list(allergies)
        if not _all_allergies_s:
            for kid in kids:
                _all_allergies_s.extend(kid.get("dietary_restrictions") or [])
        if _all_allergies_s and full_text:
            for allergen in _all_allergies_s:
                if allergen.lower() in full_text.lower():
                    warning = (
                        f"\n\n\u26a0\ufe0f Please double-check: '{allergen}' may appear "
                        "in the suggestions above. Always verify all ingredients for safety."
                    )
                    full_text += warning
                    yield (warning, None)
                    break

        # Yield final result
        planning_meta = planning_result.get("meta", {})

        yield ("", {
            "text": full_text,
            "usage": total_usage,
            "cost_usd": total_cost,
            "meta": {
                "query": search_query,
                "filters": filters,
                "recipes": recipe_titles,
                "num_recipes_retrieved": len(recipes),
                "planning_model": planning_meta.get("routed_model"),
                "planning_cache_hit": planning_meta.get("cache_hit", False),
                "synthesis_model": model,
                "streaming": True,
                "grocery": grocery_result,
                "missing_grocery": missing_grocery,
                "nutrition": nutrition_data,  # M4.5: Per-meal nutrition estimates
                "nutrition_summary": nutrition_summary,  # M4.5: Aggregated nutrition summary
            },
        })
