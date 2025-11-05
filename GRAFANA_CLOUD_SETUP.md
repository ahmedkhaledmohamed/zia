# Grafana Cloud Quick Setup Guide

## Prerequisites

✅ You have a Grafana Cloud account
✅ Your Prometheus endpoint: `https://prometheus-prod-32-prod-ca-east-0.grafana.net/api/prom`

## Step 1: Get Your Credentials

1. Go to your Grafana Cloud portal
2. Navigate to **Connections** → **Add new connection** → **Hosted Prometheus**
3. You'll need two values:
   - **Username**: A numeric ID (e.g., `123456`)
   - **Password/API Token**: Generate from **Access Policies** or **API Keys**

### To Generate an API Token:

1. In Grafana Cloud, go to **Connections** → **Hosted Prometheus**
2. Click on **"Generate now"** under the **Password/API token** section
3. Or go to **Security** → **Access Policies** → **Create access policy**
   - Name: `parenting-assistant-metrics`
   - Scopes: Select **"Metrics Publisher"** (write access to Prometheus)
   - Click **Create** and copy the token

## Step 2: Configure Grafana Agent

Edit `grafana-agent-config.yaml` and replace the placeholders:

```yaml
remote_write:
  - url: https://prometheus-prod-32-prod-ca-east-0.grafana.net/api/prom/push
    basic_auth:
      username: YOUR_PROMETHEUS_USERNAME  # Replace with your numeric username
      password: YOUR_GRAFANA_CLOUD_API_TOKEN  # Replace with your API token
```

## Step 3: Start Grafana Agent

### Option A: Docker Compose (Local Testing)

1. Edit `docker-compose.yml`
2. Uncomment the `grafana-agent` service (lines 25-34)
3. Restart services:
   ```bash
   docker compose up -d
   ```

4. Check logs:
   ```bash
   docker logs parenting-assistant-platform-grafana-agent-1
   ```

### Option B: Standalone Docker (Quick Test)

```bash
docker run -d \
  --name grafana-agent \
  -v $(pwd)/grafana-agent-config.yaml:/etc/agent-config/agent.yaml:ro \
  --network host \
  grafana/agent:latest \
  -config.file=/etc/agent-config/agent.yaml \
  -metrics.wal-directory=/tmp/agent/wal
```

Check logs:
```bash
docker logs grafana-agent
```

### Option C: Production (DigitalOcean App Platform)

Add Grafana Agent as a worker component in your DigitalOcean app spec.

## Step 4: Verify Metrics in Grafana

1. Go to Grafana Cloud → **Explore**
2. Select your **Prometheus data source**
3. Run query: `http_requests_total`
4. You should see metrics within **1-2 minutes**

Example queries to try:
```promql
# Total requests
http_requests_total

# Request rate
rate(http_requests_total[5m])

# Active connections
active_connections

# LLM token usage (once you make an AI request)
llm_tokens_total

# LLM cost tracking
llm_cost_usd_total
```

## Step 5: Create Your First Dashboard

1. In Grafana, go to **Dashboards** → **New** → **New Dashboard**
2. Click **Add visualization**
3. Select your Prometheus data source
4. Try these queries:

### Panel 1: Request Rate
```promql
rate(http_requests_total[5m])
```

### Panel 2: API Latency (P95)
```promql
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))
```

### Panel 3: Active Connections
```promql
active_connections
```

### Panel 4: LLM Token Usage
```promql
sum by(provider, model) (rate(llm_tokens_total{token_type="total"}[1h]))
```

### Panel 5: LLM Cost per Hour
```promql
sum(increase(llm_cost_usd_total[1h]))
```

## Troubleshooting

### No metrics showing up?

1. **Check agent logs**:
   ```bash
   docker logs grafana-agent
   ```

2. **Test metrics endpoint locally**:
   ```bash
   curl http://localhost:8000/v1/metrics
   ```

3. **Verify credentials**: Make sure username and password are correct

4. **Network connectivity**: Ensure agent can reach Grafana Cloud:
   ```bash
   docker exec grafana-agent curl -I https://prometheus-prod-32-prod-ca-east-0.grafana.net/api/prom/push
   ```

### Agent errors about authentication?

- Double-check your username (numeric ID)
- Regenerate your API token
- Ensure token has `MetricsPublisher` scope

### High cardinality warnings?

- This is normal for the first few hours
- Grafana will show which metrics have high cardinality
- You can add metric relabeling rules to drop labels

## Next Steps

✅ Set up alerts (see `docs/OBSERVABILITY.md`)
✅ Create dashboards for HTTP, LLM, RAG
✅ Enable Loki for log aggregation (optional)
✅ Add Grafana Agent to production deployment

## Useful Links

- [Grafana Cloud Docs](https://grafana.com/docs/grafana-cloud/)
- [Grafana Agent Configuration](https://grafana.com/docs/agent/latest/configuration/)
- [PromQL Cheat Sheet](https://promlabs.com/promql-cheat-sheet/)

---

**Need Help?**

See `docs/OBSERVABILITY.md` for complete documentation including:
- Full metrics catalog
- Alert rule templates
- Dashboard configurations
- Production deployment guide
