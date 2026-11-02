import json
import os
import socket
import sys
from pathlib import Path

base = Path(sys.argv[1]).resolve()
root = Path(sys.argv[2]).resolve()
settings = json.loads((base / "environment.json").read_text())
import subprocess

from safety import require_owned_database


def assert_owned_database():
    require_owned_database(
        settings,
        lambda cid: json.loads(
            subprocess.check_output(["docker", "inspect", cid], text=True)
        )[0],
    )


assert_owned_database()
os.environ.update(settings)
sys.path.insert(0, str(root / "backend/gateway"))
import httpx
import psycopg
import uvicorn
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
from gateway.agents import generic_agent, llm_runtime, meal_agent, routine_agent
from gateway.agents.meal_agent import _catalog, recipe_candidates
from gateway.model_router import ModelRouter
from psycopg import sql

# Provider transport is synthetic; real orchestration/validation/storage still run.
provider_events = []


def provider(request):
    if request.url.host not in {
        "api.together.xyz",
        "api.openai.com",
        "api.anthropic.com",
    }:
        raise RuntimeError("Non-fixture outbound HTTP is forbidden")
    payload = json.loads(request.content)
    messages = payload.get("messages", [])
    text = "\n".join(str(x.get("content", "")) for x in messages)
    schema = (payload.get("response_format") or {}).get("json_schema") or {}
    name = schema.get("name", "")
    props = (schema.get("schema") or {}).get("properties", {})
    if "meals" in props or "Select exactly the requested number of dinners" in text:
        user = json.loads(messages[-1]["content"])
        recipes = user["recipes"]
        out = {
            "meals": [
                {
                    "recipe_id": recipes[i % len(recipes)]["recipe_id"],
                    "servings": user["servings"],
                }
                for i in range(user["days"])
            ]
        }
    elif name == "memory_extraction":
        out = {"facts": []}
    elif name == "routine_synthesis" or "tip" in props:
        out = {
            "steps": [
                {
                    "title": "Brush teeth",
                    "description": "Brush teeth together.",
                    "duration_minutes": 2,
                },
                {
                    "title": "Pajamas",
                    "description": "Put on comfortable pajamas.",
                    "duration_minutes": 3,
                },
                {
                    "title": "Read a story",
                    "description": "Read a short book together.",
                    "duration_minutes": 5,
                },
            ],
            "tip": "Keep the same calm order each evening.",
        }
    elif "chore_type" in text:
        out = {
            "chore_type": "tidying",
            "frequency": "daily",
            "time_of_day": "evening",
            "duration_minutes": 10,
            "week": [
                {"label": day, "tasks": ["Put toys away", "Wipe the table"]}
                for day in ["Monday", "Tuesday", "Wednesday"]
            ],
        }
    elif "routine_type" in text:
        out = {
            "routine_type": "bedtime",
            "age_range": "6-8",
            "search_query": "calm bedtime routine",
        }
    else:
        out = "Try a ten-minute tidy-up together before dinner. Keep the plan simple and share one task each."
    answer = json.dumps(out) if not isinstance(out, str) else out
    provider_events.append(
        {
            "model": payload.get("model"),
            "schema": name,
            "stream": payload.get("stream", False),
        }
    )
    (base / "provider-events.json").write_text(json.dumps(provider_events, indent=2))
    if request.url.host == "api.anthropic.com":
        return httpx.Response(
            200,
            json={
                "id": "msg_local",
                "type": "message",
                "role": "assistant",
                "content": [{"type": "text", "text": answer}],
                "model": payload.get("model"),
                "stop_reason": "end_turn",
                "stop_sequence": None,
                "usage": {"input_tokens": 100, "output_tokens": 60},
            },
        )
    if payload.get("stream"):
        events = [
            {"choices": [{"delta": {"content": answer}, "finish_reason": None}]},
            {
                "choices": [{"delta": {}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 100, "completion_tokens": 60},
            },
        ]
        return httpx.Response(
            200,
            content="".join("data: " + json.dumps(e) + "\n\n" for e in events)
            + "data: [DONE]\n\n",
            headers={"content-type": "text/event-stream"},
        )
    return httpx.Response(
        200,
        json={
            "choices": [{"message": {"content": answer}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 60},
        },
    )


httpx.HTTPTransport.handle_request = lambda self, request: provider(request)


async def isolated_async_transport(self, request):
    return provider(request)


httpx.AsyncHTTPTransport.handle_async_request = isolated_async_transport


async def retrieval(*args, **kwargs):
    return []


llm_runtime.embed_and_retrieve = retrieval
meal_agent.embed_and_retrieve = retrieval
routine_agent.embed_and_retrieve = retrieval
generic_agent.embed_and_retrieve = retrieval


async def local_embedding(self, texts):
    return [[1.0 if i == n % 8 else 0.0 for i in range(8)] for n, _ in enumerate(texts)]


ModelRouter.embed = local_embedding
from gateway.auth.jwt_service import mint_jwt
from gateway.main import app
from gateway.services import knowledge_graph as kg
from gateway.services.meal_plans import PlannedMeal
from gateway.services.meal_weeks import plan_payload
from gateway.services.profile_review import task_digest
from gateway.store import artifacts, profile


def seed():
    assert_owned_database()
    dsn = os.environ["DATABASE_URL"]
    with psycopg.connect(dsn, autocommit=True) as conn:
        tables = conn.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename <> 'alembic_version'"
        ).fetchall()
        conn.execute(
            sql.SQL("TRUNCATE {} RESTART IDENTITY CASCADE").format(
                sql.SQL(",").join(sql.Identifier(t[0]) for t in tables)
            )
        )
        conn.execute(
            "INSERT INTO users(id,apple_sub) VALUES (1,'synthetic-simulator-user'),(2,'synthetic-other-user')"
        )
        conn.execute("SELECT touch_user_profile(1)")
        conn.execute("SELECT touch_user_profile(2)")
    p = {
        "household": {
            "adults": [
                {"name": "Alex", "role": "parent"},
                {"name": "Sam", "role": "parent"},
            ],
            "kids": [{"name": "Robin", "age": 7}],
        },
        "preferences": {
            "timezone": "America/Toronto",
            "onboarding_completed": True,
            "onboarding_version": 1,
            "diet": {"allergies": [], "avoid_ingredients": []},
        },
        "schedule": {"bedtime": {"weekday": "20:00", "weekend": "20:30"}},
        "pantry": {"items": []},
        "consent_ai": True,
        "consent_analytics": False,
    }
    p["preferences"]["_zia_context"] = {
        "version": 1,
        "reviews": {t: task_digest(p, t) for t in ["meals", "routines"]},
    }
    profile.update_profile(1, p)
    second = json.loads(json.dumps(p))
    second["household"] = {
        "adults": [{"name": "Casey", "role": "parent"}],
        "kids": [{"name": "Taylor", "age": 9}],
    }
    second["preferences"]["_zia_context"]["reviews"] = {
        task: task_digest(second, task) for task in ["meals", "routines"]
    }
    profile.update_profile(2, second)
    with psycopg.connect(dsn, autocommit=True) as conn:
        for user_id, fixture in [(1, p), (2, second)]:
            conn.execute(
                "UPDATE user_profiles SET preferences=%s WHERE user_id=%s",
                (json.dumps(fixture["preferences"]), user_id),
            )
    catalog = _catalog()
    ids = [
        "exp-classic-chicken-tenders",
        "exp-one-pot-mac-and-cheese",
        "exp-beef-tacos",
    ]
    recipes = recipe_candidates(
        [{"meta": {**catalog[i], "recipe_id": i}, "distance": 1} for i in ids], p, 4
    )
    meals = [
        PlannedMeal(day=i, **recipe.model_dump())
        for i, recipe in enumerate(recipes.values(), 1)
    ]
    artifacts.create_artifact(
        1, "meal_plan", "Acceptance saved dinners", plan_payload(meals, p)
    )
    kg.upsert_fact(
        1,
        {
            "subject": "Robin",
            "predicate": "likes",
            "object": "rice",
            "category": "preference",
            "confidence": 0.9,
            "evidence": "Robin likes rice.",
        },
    )
    kg.upsert_fact(
        2,
        {
            "subject": "Taylor",
            "predicate": "likes",
            "object": "apples",
            "category": "preference",
            "confidence": 0.9,
            "evidence": "Taylor likes apples.",
        },
    )
    return {"seeded": True}


seed()
events = []
faults = {}
fault_events = []


@app.middleware("http")
async def capture(request: Request, call_next):
    if request.client.host not in ["127.0.0.1", "::1"]:
        return JSONResponse({"detail": "Loopback only"}, status_code=403)
    mode = faults.get("next")
    generation = request.method == "POST" and request.url.path == "/v1/assist/stream"
    save = request.method == "POST" and request.url.path == "/v1/artifacts"
    pantry = False
    if (
        mode == "pantry_write"
        and request.method == "PATCH"
        and request.url.path == "/v1/memory/profile"
    ):
        pantry = "pantry" in await request.json()
    pantry_read = (
        mode == "pantry_read"
        and request.method == "GET"
        and request.url.path == "/v1/memory/profile"
    )
    applied = (
        (generation and mode in {"generation_http", "generation_eof"})
        or (save and mode == "save_response")
        or pantry
        or pantry_read
    )
    if applied:
        faults.clear()
        fault_events.append({"mode": mode, "path": request.url.path})
        (base / "fault-events.json").write_text(json.dumps(fault_events, indent=2))
    if applied and mode in {"generation_http", "pantry_write", "pantry_read"}:
        response = JSONResponse(
            {"detail": "Synthetic temporary failure"}, status_code=503
        )
    elif applied and mode == "generation_eof":

        async def incomplete_stream():
            yield 'event: token\ndata: {"data":"Partial synthetic response"}\n\n'

        response = StreamingResponse(
            incomplete_stream(), media_type="text/event-stream"
        )
    else:
        response = await call_next(request)
        if applied and mode == "save_response":
            # Let the real route commit before simulating a lost success response.
            async for _ in response.body_iterator:
                pass
            if response.status_code != 200:
                raise RuntimeError(
                    "Expected a committed artifact before response failure"
                )
            response = JSONResponse(
                {"detail": "Synthetic response loss after commit"}, status_code=503
            )
    events.append(
        {
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
        }
    )
    (base / "http-events.json").write_text(json.dumps(events, indent=2))
    return response


@app.get("/test/session")
def session(user_id: int = 1):
    if user_id not in (1, 2):
        raise HTTPException(
            status_code=400, detail="Only fixture accounts are supported"
        )
    return {"token": mint_jwt(user_id), "user_id": user_id}


@app.post("/test/reset")
def reset():
    faults.clear()
    return seed()


@app.post("/test/fault")
def arm_fault(mode: str):
    assert_owned_database()
    if mode not in {
        "generation_http",
        "generation_eof",
        "save_response",
        "pantry_write",
        "pantry_read",
    }:
        raise HTTPException(status_code=400, detail="Unknown synthetic fault")
    faults["next"] = mode
    return {"armed": mode}


@app.get("/test/deletion-status")
def deletion_status():
    assert_owned_database()
    with psycopg.connect(settings["DATABASE_URL"]) as conn:
        return {
            "deleted_user_remaining": conn.execute(
                "SELECT count(*) FROM users WHERE id=1"
            ).fetchone()[0],
            "other_user_remaining": conn.execute(
                "SELECT count(*) FROM users WHERE id=2"
            ).fetchone()[0],
            "deleted_profile_remaining": conn.execute(
                "SELECT count(*) FROM user_profiles WHERE user_id=1"
            ).fetchone()[0],
        }


@app.get("/test/status")
def status():
    return {
        "requests": len(events),
        "provider_calls": len(provider_events),
        "injected_faults": len(fault_events),
        "isolated": True,
    }


sock = socket.socket()
sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
sock.bind(("127.0.0.1", int((base / "server-port").read_text())))
sock.listen()
port = sock.getsockname()[1]
(base / "server.json").write_text(
    json.dumps(
        {
            "url": f"http://127.0.0.1:{port}",
            "pid": os.getpid(),
            "source_commit": settings["ZIA_ACCEPTANCE_SOURCE_COMMIT"],
            "real_api_and_database": True,
            "synthetic_providers": True,
            "retrieval": "replaced; no live embedding/index coverage",
        },
        indent=2,
    )
)
print("Actual API and disposable household ready on loopback", flush=True)
uvicorn.Server(
    uvicorn.Config(
        app, host="127.0.0.1", port=port, access_log=False, log_level="warning"
    )
).run(sockets=[sock])
