from fastapi import APIRouter, Depends, Body, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import asyncio, json, time, os, random
from datetime import datetime, timezone
from pydantic import BaseModel
from typing import Optional
import redis

from gateway.db.session import SessionLocal
from gateway.db.models import RunMetric, AgentRun
from gateway.context.builder import build_context
from gateway.model_router import ModelRouter, GenerateParams
from gateway.orchestrator.simple_planner import plan_meals_stream, plan_chores_stream, plan_routines_stream
from gateway.safety.engine import precheck, postcheck
from gateway.rate_limit import rate_limiter
from gateway.usage_limits import check_user_quota
from gateway.services.usage_summary import get_user_tier
from gateway.auth.dependencies import get_current_user

# Step 18: Agent orchestrator
from gateway.agents import ParentingOrchestrator

# Step 14: Experiments, guardrails, online eval
from gateway.experiments.config import load_experiments
from gateway.experiments.bucketer import bucket
from gateway.safety.moderation import ensure_safe_prompt, enforce_budget
from gateway.eval.queue import enqueue_eval
from gateway.observability.metrics import (
    experiment_assignments_total,
    moderation_blocks_total,
    cost_total_usd_today,
    first_plan_generated_total,
)
from gateway.store.profile import get_or_create_profile
from gateway.store.conversations import (
    get_or_create_active_conversation,
    get_conversation,
    add_message,
    get_context_messages,
)
from gateway.services import analytics
from gateway.services.knowledge_graph import extract_and_store as kg_extract_and_store

try:
    import sentry_sdk as _sentry
except ImportError:
    _sentry = None

router = APIRouter(tags=["assist"])

# Load experiments at module level
EXPERIMENTS = load_experiments()
ONLINE_EVAL_SAMPLE_PCT = float(os.getenv("ONLINE_EVAL_SAMPLE_PCT", "0.05"))

# Step 15: Redis helper for cost tracking
def _redis():
    """Get Redis client for cost tracking."""
    return redis.from_url(os.getenv("REDIS_URL"), decode_responses=True)

def _incr_cost(cost_usd: float):
    """Increment daily cost counter in Redis and update Prometheus gauge."""
    try:
        k = "cost:" + datetime.now(timezone.utc).strftime("%Y-%m-%d")
        r = _redis()
        new_total = r.incrbyfloat(k, round(cost_usd, 6))
        # Update Prometheus gauge with new total
        cost_total_usd_today.set(float(new_total))
    except Exception:
        pass  # Don't fail requests if Redis cost tracking fails

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class AssistIn(BaseModel):
    goal: str
    mode: Optional[str] = None  # "meals" | "chores" | "routines"
    budget_cents: Optional[int] = None
    conversation_id: Optional[int] = None  # Optional conversation ID for multi-turn
    plan_duration: Optional[int] = None  # M2.3: Custom plan duration in days (premium)
    # user_id is now obtained from JWT authentication, not request body

@router.post("/assist/stream", dependencies=[Depends(rate_limiter)])
async def assist_stream(
    request: Request,
    inp: AssistIn = Body(...),
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Step 31: Pass domain-specific context to build_context
    # For meals mode, pass domains=["meals"] to get meal-specific memories
    # For routines mode, pass domains=["routines"] to get routine-specific memories
    domains = None
    if inp.mode == "meals":
        domains = ["meals"]
    elif inp.mode == "routines":
        domains = ["routines"]
    elif inp.mode:
        domains = [inp.mode]

    # Step 44: Pass prompt to context builder for temporal interpretation
    # user_id now comes from JWT authentication, not request body
    context = build_context(db=db, user_id=user_id, domains=domains, prompt=inp.goal)
    # M3.5: Override language from Accept-Language header (iOS sends device locale)
    accept_lang = request.headers.get("accept-language", "")
    if accept_lang:
        # Parse primary language (e.g., "es-MX,es;q=0.9,en;q=0.8" → "es")
        primary = accept_lang.split(",")[0].split(";")[0].strip().split("-")[0].lower()
        if primary:
            context["language"] = primary

    # Add mode to context for intent classification
    if inp.mode:
        context["mode"] = inp.mode
    budget = inp.budget_cents or int(os.getenv("RUN_BUDGET_CENTS_DEFAULT","10"))

    # Multi-turn conversation handling
    conversation_id = None
    conversation_history = []
    try:
        if inp.conversation_id:
            # Use provided conversation if it belongs to user
            conv = get_conversation(inp.conversation_id, user_id)
            if conv:
                conversation_id = conv["id"]
        if not conversation_id:
            # Get or create active conversation
            conv = get_or_create_active_conversation(user_id)
            conversation_id = conv["id"]

        # Get conversation history for context
        conversation_history = get_context_messages(conversation_id, user_id)
        context["conversation_history"] = conversation_history
        context["conversation_id"] = conversation_id
    except Exception:
        # Don't fail request if conversation handling fails
        import traceback
        traceback.print_exc()

    # Safety precheck
    pc = precheck(inp.mode or "", context.get("profile",{}), inp.goal)
    if not pc["ok"]:
        async def refusal_gen():
            yield json.dumps({"event":"context","data":context})
            yield json.dumps({"event":"refusal","data":pc["refusal_text"]})
            yield json.dumps({"event":"done","elapsed_ms": 0})
        return StreamingResponse(refusal_gen(), media_type="text/event-stream")

    # Step 14: Safety guardrails (medical content, budget enforcement)
    try:
        profile = context.get("profile", {})
        user_age = profile.get("age")
        ensure_safe_prompt(inp.goal, age=user_age)

        # Budget enforcement (convert cents to USD)
        max_budget_usd = budget / 100.0
        enforce_budget(max_budget_usd)
    except Exception as e:
        # Guardrail blocked the request - track in metrics
        error_msg = str(e.detail if hasattr(e, 'detail') else e)

        # Determine block reason for metrics
        if "medical" in error_msg.lower():
            moderation_blocks_total.labels(reason="medical").inc()
        elif "budget" in error_msg.lower() or "cap" in error_msg.lower():
            moderation_blocks_total.labels(reason="budget_exceeded").inc()
        elif "age" in error_msg.lower():
            moderation_blocks_total.labels(reason="age_inappropriate").inc()
        else:
            moderation_blocks_total.labels(reason="other").inc()

        async def guardrail_refusal_gen():
            yield json.dumps({"event":"context","data":context})
            yield json.dumps({"event":"refusal","data":error_msg})
            yield json.dumps({"event":"done","elapsed_ms": 0})
        return StreamingResponse(guardrail_refusal_gen(), media_type="text/event-stream")

    # Usage quota check
    quota_status = check_user_quota(db, user_id)
    if not quota_status["allowed"]:
        async def quota_exceeded_gen():
            yield json.dumps({"event":"context","data":context})
            yield json.dumps({
                "event":"quota_exceeded",
                "data":{
                    "message": f"Monthly quota exceeded. You've used {quota_status['used']}/{quota_status['quota']} requests.",
                    "quota": quota_status["quota"],
                    "used": quota_status["used"],
                    "reset_date": quota_status["reset_date"]
                }
            })
            yield json.dumps({"event":"done","elapsed_ms": 0})
        return StreamingResponse(quota_exceeded_gen(), media_type="text/event-stream")

    # M2.3: Premium feature gating — leftover planner and custom plan duration
    _LEFTOVER_KEYWORDS = ("leftover", "leftovers", "use up", "what can i make with", "remaining ingredients")
    goal_lower = inp.goal.lower()
    is_leftover_intent = inp.mode == "meals" and any(kw in goal_lower for kw in _LEFTOVER_KEYWORDS)

    tier = get_user_tier(user_id, db)
    is_premium = tier in ("premium", "founder")

    if is_leftover_intent and not is_premium:
        async def premium_required_gen():
            yield json.dumps({"event": "context", "data": context})
            yield json.dumps({"event": "premium_required", "data": {"feature": "leftover_planner", "message": "Leftover planning is a Premium feature. Upgrade to reduce food waste."}})
            yield json.dumps({"event": "done", "elapsed_ms": 0})
        return StreamingResponse(premium_required_gen(), media_type="text/event-stream")

    if inp.plan_duration and inp.plan_duration != 7 and not is_premium:
        async def duration_premium_gen():
            yield json.dumps({"event": "context", "data": context})
            yield json.dumps({"event": "premium_required", "data": {"feature": "custom_plan_duration", "message": "Custom plan duration is a Premium feature. Upgrade for flexible planning."}})
            yield json.dumps({"event": "done", "elapsed_ms": 0})
        return StreamingResponse(duration_premium_gen(), media_type="text/event-stream")

    # Pass premium context to agents
    context["is_premium"] = is_premium
    context["is_leftover_intent"] = is_leftover_intent
    if inp.plan_duration:
        context["plan_duration"] = inp.plan_duration

    # Step 14: Experiment bucketing for model selection
    variant = "A"  # Default
    model_plan = os.getenv("MODEL_PLANNING", "anthropic/claude-3-5-sonnet-latest")
    model_syn = os.getenv("MODEL_SYNTHESIS", "openai/gpt-4o-mini")

    if "plan_model_ab" in EXPERIMENTS:
        exp = EXPERIMENTS["plan_model_ab"]
        variant = bucket(user_id, exp)

        # Track experiment assignment in metrics
        experiment_assignments_total.labels(experiment=exp.key, variant=variant).inc()

        if variant == "B":
            # Override with variant B models
            model_plan = os.getenv("MODEL_PLANNING_B", model_plan)
            model_syn = os.getenv("MODEL_SYNTHESIS_B", model_syn)

    # Create router with potentially overridden models
    router_instance = ModelRouter()
    router_instance.model_planning = model_plan
    router_instance.model_synthesis = model_syn

    analytics.capture(user_id, "ai_request_started", {
        "mode": inp.mode or "generic",
    })

    # M0.2: Sentry breadcrumb for request start
    if _sentry:
        _sentry.add_breadcrumb(category="assist", message="AI request started", data={"mode": inp.mode or "generic"})

    async def event_gen():
        start = time.perf_counter()
        yield json.dumps({"event":"context","data":context})
        await asyncio.sleep(0.05)

        # Store user message in conversation (fire-and-forget)
        if conversation_id:
            try:
                add_message(
                    conversation_id=conversation_id,
                    user_id=user_id,
                    role="user",
                    content=inp.goal,
                )
            except Exception:
                pass  # Don't fail if message persistence fails

        # Step 18: Use agent orchestrator instead of direct planner calls
        orchestrator = ParentingOrchestrator(db)

        # Initialize mode for metrics tracking
        mode = inp.mode or "generic"
        result = None

        try:
            # ALL MODES NOW STREAM: Use streaming for consistent UX
            full_text = ""

            async for token, final_result in orchestrator.run_streaming(
                user_id=user_id,
                prompt=pc["goal_sanitized"],
                context=context,
            ):
                if token:
                    # Emit each token for real-time display
                    yield json.dumps({"event":"token","data":token})
                if final_result:
                    result = final_result
                    full_text = final_result["text"]

            # Apply safety postcheck
            mode = result["meta"].get("intent", inp.mode or "generic") if result else "generic"
            chk = postcheck(mode, full_text)
            final_text = chk["text"]
            final_answer = final_text

            # Build meta with intent/agent info
            meta = result.get("meta", {}) if result else {}

            # Emit final event with full response
            yield json.dumps({
                "event":"final",
                "data":{
                    "plan_text": final_text,
                    "meta": meta,
                    "conversation_id": conversation_id
                }
            })

            # Store assistant message in conversation (fire-and-forget)
            if conversation_id and final_text:
                try:
                    add_message(
                        conversation_id=conversation_id,
                        user_id=user_id,
                        role="assistant",
                        content=final_text,
                        intent=mode,
                    )
                except Exception:
                    pass  # Don't fail if message persistence fails

            # M4.1: Background knowledge graph extraction (fire-and-forget)
            if final_text and inp.goal:
                try:
                    profile_data = context.get("profile", {})
                    kg_extract_and_store(
                        user_id=user_id,
                        user_message=inp.goal,
                        ai_response=final_text[:800],
                        profile=profile_data,
                    )
                except Exception:
                    pass  # Don't fail if knowledge extraction fails

            # Update router_instance token counts for metrics tracking
            if result:
                usage = result.get("usage", {})
                router_instance.input_tokens = usage.get("input_tokens", 0)
                router_instance.output_tokens = usage.get("output_tokens", 0)
                router_instance.total_tokens = usage.get("total_tokens", 0)

        except Exception as e:
            # Error handling - emit error event
            import traceback
            traceback.print_exc()

            # M0.2: Capture assist errors in Sentry
            if _sentry:
                _sentry.capture_exception(e)

            yield json.dumps({
                "event":"error",
                "data": str(e)
            })
            final_answer = ""

        elapsed = int((time.perf_counter()-start)*1000)

        # Calculate cost from actual token usage
        cost_cents = max(1, int(router_instance.total_tokens * 0.00005))

        # Step 15: Track daily cost in Redis
        _incr_cost(cost_cents / 100.0)

        # Persist agent run with token tracking and metadata
        try:
            agent_run = AgentRun(
                user_id=user_id,
                graph=mode,
                state={
                    "goal": inp.goal,
                    "mode": mode,
                    "meta": result.get("meta", {})  # Include similarity scores and other metadata
                },
                cost_cents=cost_cents,
                duration_ms=elapsed,
                input_tokens=router_instance.input_tokens,
                output_tokens=router_instance.output_tokens,
                total_tokens=router_instance.total_tokens,
                models_used=router_instance.models_used
            )
            with SessionLocal() as s:
                s.add(agent_run)
                s.commit()
                s.refresh(agent_run)
                run_id = agent_run.id

                # Step 40: Check if this is user's first plan (for activation metrics)
                run_count = s.query(AgentRun).filter(AgentRun.user_id == user_id).count()
                if run_count == 1:
                    # First successful plan - track activation metric
                    try:
                        user_profile = get_or_create_profile(user_id)
                        beta_cohort = user_profile.get("preferences", {}).get("beta_cohort", "unknown")
                        first_plan_generated_total.labels(
                            intent=mode,
                            beta_cohort=beta_cohort
                        ).inc()
                    except Exception:
                        pass  # Don't fail if metrics tracking fails

            # Also persist run metric for backwards compatibility
            rm = RunMetric(
                run_id=run_id,
                latency_ms=elapsed,
                cost_cents=cost_cents,
                model_meta={"mode": mode, "tokens": router_instance.total_tokens}
            )
            with SessionLocal() as s:
                s.add(rm)
                s.commit()
        except Exception as e:
            # Log but don't fail the request
            import traceback
            traceback.print_exc()

        # Step 14: Online eval sampling (5% of requests)
        try:
            if final_answer and random.random() < ONLINE_EVAL_SAMPLE_PCT:
                eval_payload = {
                    "user_id": user_id,
                    "case_type": mode,
                    "prompt": inp.goal,
                    "answer": final_answer,
                    "model_plan": model_plan,
                    "model_syn": model_syn,
                    "latency_ms": elapsed,
                    "tokens_prompt": router_instance.input_tokens,
                    "tokens_completion": router_instance.output_tokens,
                    "cost_usd": cost_cents / 100.0,
                    "expect": {}  # Could add domain-specific expectations
                }
                enqueue_eval(eval_payload)
        except Exception as e:
            # Don't fail request if eval sampling fails
            import traceback
            traceback.print_exc()

        analytics.capture(user_id, "ai_request_completed", {
            "mode": mode,
            "intent": mode,
            "duration_ms": elapsed,
            "model_used": ",".join(router_instance.models_used) if router_instance.models_used else "",
            "cost_cents": cost_cents,
        })

        yield json.dumps({"event":"done","elapsed_ms": elapsed, "conversation_id": conversation_id})
    return StreamingResponse(event_gen(), media_type="text/event-stream")


# --- M2.3: Smart Substitutions (premium-only) ---

class SubstitutionsIn(BaseModel):
    ingredient: str
    recipe_title: str
    recipe_ingredients: list[str] = []


@router.post("/assist/substitutions", dependencies=[Depends(rate_limiter)])
async def get_substitutions_endpoint(
    inp: SubstitutionsIn = Body(...),
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get smart ingredient substitutions (premium only)."""
    from gateway.services.substitutions import get_substitutions
    from gateway.store.profile import get_or_create_profile

    tier = get_user_tier(user_id, db)
    if tier not in ("premium", "founder"):
        from fastapi import HTTPException
        raise HTTPException(
            status_code=403,
            detail="Smart substitutions are a Premium feature. Upgrade to get ingredient alternatives.",
        )

    # Get dietary restrictions from profile
    profile = get_or_create_profile(user_id)
    diet = (profile.get("preferences") or {}).get("diet") or {}
    restrictions = (diet.get("allergies") or []) + (diet.get("avoid_ingredients") or [])

    substitutions = get_substitutions(
        ingredient=inp.ingredient,
        recipe_title=inp.recipe_title,
        recipe_ingredients=inp.recipe_ingredients,
        dietary_restrictions=restrictions,
    )

    return {"substitutions": substitutions}
