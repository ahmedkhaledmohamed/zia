import os
import json
import time
import httpx
import yaml
import pathlib
from typing import Dict, Any
from eval.judge import llm_judge, weighted_score, JudgeWeights

OUT_DIR = pathlib.Path("eval/results")
OUT_DIR.mkdir(parents=True, exist_ok=True)

def read_jsonl(path):
    with open(path) as f:
        for line in f:
            if line.strip():
                yield json.loads(line)

def parse_sse_stream(s: str):
    """Parse SSE stream to extract final answer text."""
    final_data = None
    for line in s.splitlines():
        line = line.strip()
        if not line:
            continue
        # SSE format: each JSON object is a line
        try:
            obj = json.loads(line)
            if obj.get("event") == "final":
                final_data = obj.get("data", {})
        except Exception:
            pass

    # Extract text from final data
    if final_data:
        # Could be plan_text (meals), summary (chores), or routine_text (routines)
        text = final_data.get("plan_text") or final_data.get("summary") or final_data.get("routine_text", "")
        return text.strip()

    # Fallback: return last 1000 chars
    return s[-1000:].strip()

def cost_estimate(provider_model: str, prompt_toks: int, comp_toks: int) -> float:
    """Estimate cost based on model pricing."""
    price = {
        "openai/gpt-4o-mini": (0.15/1e6, 0.6/1e6),
        "anthropic/claude-3-5-sonnet-latest": (3.0/1e6, 15.0/1e6)
    }.get(provider_model, (0.2/1e6, 0.8/1e6))
    return prompt_toks * price[0] + comp_toks * price[1]

def infer_mode(case_id: str) -> str:
    """Infer mode from case ID."""
    if "meals" in case_id:
        return "meals"
    elif "routine" in case_id:
        return "routines"
    elif "chore" in case_id:
        return "chores"
    return "meals"  # default

def run_suite():
    with open("eval/config.yaml") as f:
        cfg = yaml.safe_load(f)

    weights = JudgeWeights(**cfg["metrics"]["weights"])
    base = cfg["base_url"].rstrip("/")
    url = base + cfg["endpoint"]
    jwt = cfg.get("jwt")
    judge_model = cfg["metrics"]["judge_model"]

    suite_id = f"{cfg['suite']}_{int(time.time())}"
    total_cost = 0.0
    rows = []

    goldset_files = [
        "eval/goldset/parenting_meals.jsonl",
        "eval/goldset/routines.jsonl"
    ]

    for file in goldset_files:
        if not pathlib.Path(file).exists():
            print(f"⚠️  Skipping {file} (not found)")
            continue

        for case in read_jsonl(file):
            mode = infer_mode(case["id"])

            # Build request body matching AssistIn schema
            body = {
                "user_id": 999,  # Test user ID
                "goal": case["prompt"],
                "mode": mode,
                "budget_cents": 10
            }

            headers = {
                "Accept": "text/event-stream",
                "Content-Type": "application/json"
            }
            if jwt and jwt != "DEV_JWT_OPTIONAL":
                headers["Authorization"] = f"Bearer {jwt}"

            t0 = time.perf_counter()
            try:
                with httpx.Client(timeout=60) as client:
                    r = client.post(url, headers=headers, json=body)
                    raw = r.text
            except Exception as e:
                print(f"❌ {case['id']}: request failed: {e}")
                continue

            lat_ms = int((time.perf_counter() - t0) * 1000)

            # Parse answer from SSE stream
            answer = parse_sse_stream(raw)

            if not answer:
                print(f"⚠️  {case['id']}: no answer extracted")
                answer = "[no answer]"

            # Token usage (heuristic: ~4 chars per token)
            prompt_toks = max(128, len(case["prompt"]) // 4)
            comp_toks = max(128, len(answer) // 4)
            cost = cost_estimate(cfg["model_under_test"]["synthesis"], prompt_toks, comp_toks)
            total_cost += cost

            # Judge the answer
            scores, raw_judge = llm_judge(answer, case, judge_model)
            wscore = weighted_score(scores, weights)

            rows.append({
                "suite": cfg["suite"],
                "case_id": case["id"],
                "latency_ms": lat_ms,
                "scores": scores,
                "weighted": round(wscore, 3),
                "cost_usd": round(cost, 5),
                "model_plan": cfg["model_under_test"]["planning"],
                "model_syn": cfg["model_under_test"]["synthesis"],
                "answer": answer[:2000]
            })

            print(f"{case['id']}: score={wscore:.3f} latency={lat_ms}ms cost=${cost:.4f}")

            if total_cost > cfg["budgets"]["max_usd_per_run"]:
                print(f"💰 Budget cap reached (${total_cost:.2f}), stopping.")
                break

    out_path = OUT_DIR / f"{suite_id}.json"
    with open(out_path, "w") as f:
        json.dump(rows, f, indent=2)

    print(f"\n✅ Wrote {out_path}")
    print(f"📊 Total cost: ${total_cost:.4f}")
    print(f"📈 Cases evaluated: {len(rows)}")
    if rows:
        avg_score = sum(r["weighted"] for r in rows) / len(rows)
        avg_latency = sum(r["latency_ms"] for r in rows) / len(rows)
        print(f"📊 Avg weighted score: {avg_score:.3f}")
        print(f"⏱️  Avg latency: {avg_latency:.0f}ms")

if __name__ == "__main__":
    run_suite()
