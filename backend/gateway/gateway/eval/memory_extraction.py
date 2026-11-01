"""Bounded synthetic memory evaluation; defaults to a request-free dry run."""

import argparse
import fcntl
import hashlib
import inspect
import json
import os
import stat
import tempfile
import time
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import httpx

from gateway.agents.llm_runtime import ProviderRequestError
from gateway.model_router.task_policy import TEXT_MODELS, policy_for, structured_chat
from gateway.services.knowledge_graph import (
    _normalized_statement,
    extraction_request,
    validate_extraction,
)

CORPUS = Path(__file__).parent / "goldset/memory_extraction_v1.json"
PRICE_SOURCE = "https://docs.together.ai/docs/serverless/models"


def _write(path: Path, value: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        json.dump(value, handle, indent=2, ensure_ascii=False)
        handle.flush()
        os.fsync(handle.fileno())
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _key_from_file(path: Path):
    info = path.stat()
    if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) & 0o077:
        raise ValueError("Evaluation key file must be owned by this user with permissions 600")
    values = [line.partition("=")[2].strip().strip("\"'") for line in path.read_text().splitlines()
              if line.partition("=")[0].strip() == "TOGETHER_API_KEY"]
    if len(values) != 1 or not values[0]:
        raise ValueError("Evaluation key file needs exactly one TOGETHER_API_KEY entry")
    os.environ["TOGETHER_API_KEY"] = values[0]


def _signature(facts):
    return {(_normalized_statement(fact["evidence"]), fact["category"]) for fact in facts}


def evaluate(output: Path, ledger_path: Path | None = None, *, allow_paid=False, key_file=None,
             corpus_version=1):
    if corpus_version not in (1, 2, 3):
        raise ValueError("Only maintained synthetic corpus versions are accepted")
    corpus_path = CORPUS if corpus_version == 1 else CORPUS.with_name(f"memory_extraction_v{corpus_version}.json")
    corpus = json.loads(corpus_path.read_text())
    if corpus.get("data") != "synthetic" or corpus.get("version") != corpus_version:
        raise ValueError("Only the versioned synthetic corpus is accepted")
    cases = corpus["cases"]
    policy = policy_for("memory_extraction")
    specification = TEXT_MODELS.get(policy.model)
    if specification is None:
        raise ValueError("Evaluation pricing has not been verified for this model")
    input_price = specification.input_usd_per_million
    output_price = specification.output_usd_per_million
    context_limit = specification.context_tokens
    for case in cases:
        extraction_request(case["user_message"])
    # Reserve the cost of the entire model context plus max output. Missing
    # usage, errors or interrupted requests keep their reservation booked.
    reserve = (context_limit * input_price + policy.max_tokens * output_price) / 1_000_000
    messages, schema = extraction_request(cases[0]["user_message"])
    contract = json.dumps({"system": messages[0]["content"], "schema": schema}, sort_keys=True)
    report = {"mode": "live" if allow_paid else "dry_run", "model": policy.model,
              "corpus_version": corpus_version, "cases": len(cases), "price_source": PRICE_SOURCE,
              "policy_version": policy.version,
              "corpus_sha256": hashlib.sha256(corpus_path.read_bytes()).hexdigest(),
              "request_contract_sha256": hashlib.sha256(contract.encode()).hexdigest(),
              "extraction_source_sha256": hashlib.sha256(
                  Path(inspect.getfile(validate_extraction)).read_bytes()).hexdigest(),
              "max_reservation_per_call_usd": float(reserve), "results": []}
    if not allow_paid:
        report["live_calls"] = 0
        report["maximum_run_reservation_usd"] = float(reserve * len(cases))
        _write(output, report)
        return report
    if ledger_path is None:
        raise ValueError("Paid evaluations require an approved budget ledger")
    if key_file is not None:
        _key_from_file(key_file)
    if not os.getenv("TOGETHER_API_KEY"):
        raise ValueError("TOGETHER_API_KEY is not available; no requests made")
    with ledger_path.with_suffix(ledger_path.suffix + ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        ledger = json.loads(ledger_path.read_text())
        cap = Decimal(str(ledger.get("approved_cap_usd", 0)))
        if not Decimal(0) < cap <= Decimal(5):
            raise ValueError("An explicit evaluation approval up to US$5 is required")
        today = datetime.now(UTC).date().isoformat()
        if ledger.get("pricing_verified_at") != today:
            raise ValueError("Verify current Together pricing in the ledger before paid evaluation")
        verified = ledger.get("verified_model_prices", {}).get(policy.model, {})
        if (verified.get("input_usd_per_million") != float(input_price)
                or verified.get("output_usd_per_million") != float(output_price)
                or verified.get("context_tokens") != context_limit):
            raise ValueError("This model's current price and context limit need explicit verification")
        for case in cases:
            spent = Decimal(str(ledger.get("spent_usd", 0)))
            if spent + reserve > cap:
                report["stopped"] = "budget_cap"
                break
            entry = {"case": case["id"], "status": "reserved", "booked_usd": float(reserve)}
            ledger.setdefault("entries", []).append(entry)
            ledger["spent_usd"] = float(spent + reserve)
            ledger["live_calls"] = ledger.get("live_calls", 0) + 1
            _write(ledger_path, ledger)
            started = time.monotonic()
            observed = {"case": case["id"], "status": "provider_error"}
            try:
                messages, schema = extraction_request(case["user_message"])
                response = structured_chat("memory_extraction", messages, schema)
                usage = response.get("usage", {})
                tokens_in, tokens_out = usage.get("input_tokens"), usage.get("output_tokens")
                if (type(tokens_in) is int and 0 < tokens_in <= context_limit
                        and type(tokens_out) is int and 0 < tokens_out <= policy.max_tokens):
                    charge = (tokens_in * input_price + tokens_out * output_price) / 1_000_000
                    ledger["spent_usd"] = float(spent + charge)
                    entry["booked_usd"] = float(charge)
                    entry["usage"] = usage
                observed["status"] = "invalid_output"
                facts = validate_extraction(response["text"], case["user_message"])
                observed.update({"status": "pass" if (len(facts) == len(case["expected_facts"])
                                 and _signature(facts) == _signature(case["expected_facts"]))
                                 else "mismatch", "facts": facts})
            except (httpx.HTTPError, ProviderRequestError, ValueError, KeyError, TypeError) as error:
                # Exception text and provider bodies may contain credentials.
                observed["error_type"] = type(error).__name__
            observed["duration_ms"] = round((time.monotonic() - started) * 1000)
            entry["status"] = observed["status"]
            _write(ledger_path, ledger)
            report["results"].append(observed)
            report["booked_budget_usd"] = ledger["spent_usd"]
            _write(output, report)
            print(json.dumps({key: observed[key] for key in ("case", "status", "duration_ms")}), flush=True)
            if observed["status"] == "provider_error":
                report["stopped"] = "provider_error"
                break
        report["passed"] = sum(result["status"] == "pass" for result in report["results"])
        report["live_calls"] = len(report["results"])
        _write(output, report)
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--allow-paid", action="store_true")
    mode.add_argument("--dry-run", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--key-file", type=Path)
    parser.add_argument("--corpus-version", type=int, choices=(1, 2, 3), default=1)
    args = parser.parse_args()
    try:
        report = evaluate(args.output, args.ledger, allow_paid=args.allow_paid,
                          key_file=args.key_file, corpus_version=args.corpus_version)
    except (ValueError, OSError) as error:
        raise SystemExit(str(error)) from None
    if args.allow_paid and report.get("passed") != report["cases"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
