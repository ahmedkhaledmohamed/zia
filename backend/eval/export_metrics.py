import json
import sys

# Usage: python -m eval.export_metrics eval/results/<file>.json http://pushgateway:9091

def p95(xs):
    """Calculate 95th percentile."""
    if not xs:
        return 0
    xs = sorted(xs)
    return xs[int(0.95 * (len(xs) - 1))]

def main():
    if len(sys.argv) < 3:
        print("Usage: python -m eval.export_metrics <results.json> <pushgateway_url>")
        print("\nExample: python -m eval.export_metrics eval/results/parenting_v1_1234567890.json http://localhost:9091")
        print("\nNote: This requires prometheus_client to be installed:")
        print("  pip install prometheus-client")
        sys.exit(1)

    path = sys.argv[1]
    pushgw = sys.argv[2]

    try:
        from prometheus_client import CollectorRegistry, Gauge, push_to_gateway
    except ImportError:
        print("❌ prometheus_client not installed. Install with: pip install prometheus-client")
        sys.exit(1)

    with open(path) as f:
        data = json.load(f)

    if not data:
        print("⚠️  No data in results file")
        sys.exit(0)

    reg = CollectorRegistry()
    g_score = Gauge("eval_weighted_score", "Weighted quality score", ["suite"], registry=reg)
    g_lat = Gauge("eval_p95_latency_ms", "P95 latency (eval)", ["suite"], registry=reg)
    g_cost = Gauge("eval_total_cost_usd", "Total cost (eval)", ["suite"], registry=reg)

    suite = data[0]["suite"] if data else "unknown"
    scores = [d["weighted"] for d in data]
    lats = [d["latency_ms"] for d in data]
    total_cost = sum(d["cost_usd"] for d in data)

    avg_score = sum(scores) / max(1, len(scores))
    p95_latency = p95(lats)

    g_score.labels(suite).set(avg_score)
    g_lat.labels(suite).set(p95_latency)
    g_cost.labels(suite).set(total_cost)

    push_to_gateway(pushgw, job="eval_harness", registry=reg)
    print(f"✅ Pushed metrics to {pushgw}")
    print(f"   - eval_weighted_score{{suite=\"{suite}\"}} = {avg_score:.3f}")
    print(f"   - eval_p95_latency_ms{{suite=\"{suite}\"}} = {p95_latency:.0f}")
    print(f"   - eval_total_cost_usd{{suite=\"{suite}\"}} = {total_cost:.4f}")

if __name__ == "__main__":
    main()
