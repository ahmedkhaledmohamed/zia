#!/usr/bin/env python3
"""
Compare latest eval results against production baseline.

Outputs comparison table showing:
- Latency changes
- Quality score changes
- Pass/fail against thresholds
"""

import json
import glob
import sys
from pathlib import Path
from typing import Dict, Any, Optional, Union, List

# Thresholds for regression detection
LATENCY_INCREASE_PCT = 15  # Fail if >15% slower
QUALITY_DROP = 0.10         # Fail if score drops >0.10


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


def load_baseline() -> Optional[Dict[str, Any]]:
    """Load the most recent production baseline."""
    benchmarks_dir = Path(__file__).parent.parent / "benchmarks"
    if not benchmarks_dir.exists():
        print("⚠️  No benchmarks directory found")
        return None

    # Find latest production baseline
    baseline_files = sorted(benchmarks_dir.glob("*-production-*.json"),
                           key=lambda p: p.name, reverse=True)

    if not baseline_files:
        print("⚠️  No production baseline found")
        return None

    with open(baseline_files[0]) as f:
        baseline = json.load(f)

    print(f"📊 Comparing against baseline: {baseline_files[0].name}")
    return baseline


def calculate_metrics(results) -> Dict[str, float]:
    """Extract metrics from eval results.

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
        return {"avg_latency_ms": 0, "avg_quality": 0, "test_count": 0, "p95_latency_ms": 0}

    if not cases:
        return {"avg_latency_ms": 0, "avg_quality": 0, "test_count": 0, "p95_latency_ms": 0}

    latencies = [c.get("latency_ms", 0) for c in cases if "latency_ms" in c]
    qualities = [c.get("weighted", 0) for c in cases if "weighted" in c]

    return {
        "avg_latency_ms": sum(latencies) / len(latencies) if latencies else 0,
        "p95_latency_ms": sorted(latencies)[int(len(latencies) * 0.95)] if len(latencies) > 1 else (latencies[0] if latencies else 0),
        "avg_quality": sum(qualities) / len(qualities) if qualities else 0,
        "test_count": len(cases)
    }


def compare(results: Union[List[Dict[str, Any]], Dict[str, Any]], baseline: Dict[str, Any]) -> bool:
    """Compare results against baseline. Returns True if within thresholds."""
    current = calculate_metrics(results)
    base = baseline.get("summary", {})

    base_latency = base.get("avg_latency_ms", 0)
    base_quality = base.get("avg_quality_score", 0)

    # Calculate changes
    latency_change_pct = ((current["avg_latency_ms"] - base_latency) / base_latency * 100) if base_latency else 0
    quality_change = current["avg_quality"] - base_quality

    # Print comparison table
    print("\n" + "="*60)
    print("📊 BENCHMARK COMPARISON")
    print("="*60)
    print(f"{'Metric':<30} {'Current':<12} {'Baseline':<12} {'Change'}")
    print("-"*60)
    print(f"{'Avg Latency (ms)':<30} {current['avg_latency_ms']:<12.0f} {base_latency:<12.0f} {latency_change_pct:+.1f}%")
    print(f"{'P95 Latency (ms)':<30} {current['p95_latency_ms']:<12.0f} {base.get('p95_latency_ms', 0):<12.0f}")
    print(f"{'Quality Score':<30} {current['avg_quality']:<12.2f} {base_quality:<12.2f} {quality_change:+.2f}")
    print(f"{'Test Cases':<30} {current['test_count']:<12}")
    print("="*60)

    # Check thresholds
    latency_ok = latency_change_pct <= LATENCY_INCREASE_PCT
    quality_ok = quality_change >= -QUALITY_DROP

    if latency_ok and quality_ok:
        print("✅ PASSED - Metrics within acceptable thresholds")
        return True
    else:
        print("❌ FAILED - Regression detected:")
        if not latency_ok:
            print(f"   • Latency increased by {latency_change_pct:.1f}% (threshold: {LATENCY_INCREASE_PCT}%)")
        if not quality_ok:
            print(f"   • Quality dropped by {abs(quality_change):.2f} (threshold: {QUALITY_DROP})")
        return False


def main():
    """Main comparison logic."""
    results = load_latest_results()
    if not results:
        print("⚠️  Skipping comparison - no results")
        sys.exit(0)

    baseline = load_baseline()
    if not baseline:
        print("⚠️  Skipping comparison - no baseline")
        print("💡 Create a baseline first by running eval and saving to benchmarks/")
        sys.exit(0)

    passed = compare(results, baseline)

    # Exit with 0 even if failed (don't block workflow)
    # Just show the comparison for visibility
    sys.exit(0)


if __name__ == "__main__":
    main()
