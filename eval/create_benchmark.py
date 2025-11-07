#!/usr/bin/env python3
"""
Create benchmark snapshot from latest eval results.

Extracts summary metrics and saves to benchmarks/ directory.
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, Union, List


def load_latest_results() -> Optional[Union[List[Dict[str, Any]], Dict[str, Any]]]:
    """Load the most recent eval results.

    Returns either:
    - List of test cases (current format from run_eval.py)
    - Dict with test_cases key (legacy format)
    """
    results_dir = Path(__file__).parent / "results"
    if not results_dir.exists():
        print("❌ No eval results found")
        return None

    result_files = sorted(results_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not result_files:
        print("❌ No eval result files found")
        return None

    with open(result_files[0]) as f:
        return json.load(f)


def load_config() -> Dict[str, Any]:
    """Load eval config for model info."""
    config_path = Path(__file__).parent / "config.yaml"
    if not config_path.exists():
        return {}

    import yaml
    with open(config_path) as f:
        return yaml.safe_load(f)


def extract_benchmark(results: Union[List[Dict[str, Any]], Dict[str, Any]], config: Dict[str, Any]) -> Dict[str, Any]:
    """Extract benchmark data from eval results.

    Handles two formats:
    1. List of test cases: [{case1}, {case2}, ...]
    2. Dict with test_cases: {"test_cases": [...], "summary": {...}}
    """
    # Handle both list and dict formats
    if isinstance(results, list):
        cases = results
    elif isinstance(results, dict):
        cases = results.get("test_cases", [])
    else:
        cases = []

    # Calculate summary metrics
    latencies = [c.get("latency_ms", 0) for c in cases if "latency_ms" in c]
    # Use 'weighted' field which is what run_eval.py actually saves
    qualities = [c.get("weighted", 0) for c in cases if "weighted" in c]
    costs = [c.get("cost_usd", 0) for c in cases if "cost_usd" in c]

    avg_latency = sum(latencies) / len(latencies) if latencies else 0
    p95_latency = sorted(latencies)[int(len(latencies) * 0.95)] if len(latencies) > 1 else (latencies[0] if latencies else 0)
    avg_quality = sum(qualities) / len(qualities) if qualities else 0
    total_cost = sum(costs)

    # Determine status
    if avg_latency > 15000 or avg_quality < 0.70:
        status = "critical"
    elif avg_latency > 10000 or avg_quality < 0.85:
        status = "degraded"
    else:
        status = "healthy"

    # Build benchmark object
    benchmark = {
        "date": datetime.now().strftime("%Y-%m-%d"),
        "environment": "ci",
        "deployment": "github-actions",
        "version": os.getenv("GITHUB_SHA", "unknown")[:7],
        "models": config.get("model_under_test", {}),
        "test_cases": [
            {
                "id": c.get("id", "unknown"),
                "description": c.get("prompt", "")[:50] + "..." if c.get("prompt") else "No description",
                "mode": c.get("mode", "unknown"),
                "metrics": {
                    "latency_ms": c.get("latency_ms", 0),
                    "quality_score": c.get("weighted", 0),  # Use 'weighted' which is what run_eval.py saves
                    "cost_usd": c.get("cost_usd", 0)
                }
            }
            for c in cases
        ],
        "summary": {
            "avg_latency_ms": round(avg_latency, 0),
            "p95_latency_ms": round(p95_latency, 0),
            "avg_quality_score": round(avg_quality, 2),
            "total_cost_usd": round(total_cost, 4),
            "test_count": len(cases),
            "status": status
        },
        "notes": [
            f"Automated benchmark from CI run",
            f"GitHub SHA: {os.getenv('GITHUB_SHA', 'unknown')[:7]}",
            f"Branch: {os.getenv('GITHUB_REF', 'unknown')}"
        ]
    }

    return benchmark


def save_benchmark(benchmark: Dict[str, Any]) -> Path:
    """Save benchmark to benchmarks/ directory."""
    benchmarks_dir = Path(__file__).parent.parent / "benchmarks"
    benchmarks_dir.mkdir(exist_ok=True)

    # Filename: YYYY-MM-DD-ci-{sha}.json
    sha = os.getenv("GITHUB_SHA", "unknown")[:7]
    filename = f"{benchmark['date']}-ci-{sha}.json"
    filepath = benchmarks_dir / filename

    with open(filepath, "w") as f:
        json.dump(benchmark, f, indent=2)

    return filepath


def main():
    """Main benchmark creation logic."""
    results = load_latest_results()
    if not results:
        print("❌ Cannot create benchmark - no results")
        sys.exit(1)

    config = load_config()
    benchmark = extract_benchmark(results, config)
    filepath = save_benchmark(benchmark)

    print(f"✅ Benchmark created: {filepath.name}")
    print(f"   Status: {benchmark['summary']['status']}")
    print(f"   Avg Latency: {benchmark['summary']['avg_latency_ms']:.0f}ms")
    print(f"   Avg Quality: {benchmark['summary']['avg_quality_score']:.2f}")


if __name__ == "__main__":
    main()
