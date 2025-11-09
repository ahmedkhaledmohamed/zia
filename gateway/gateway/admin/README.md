# Step 15: Admin & Ops Endpoints

Secure admin endpoints for monitoring, configuration, and operational insights.

## Overview

Provides authenticated admin-only endpoints for:
- Viewing experiment configuration
- Comprehensive health checks
- Daily cost aggregation and reporting

## Authentication

All `/v1/admin/*` endpoints require:
1. Valid JWT authentication (like any protected endpoint)
2. User ID must be in the `ADMIN_ALLOWLIST_USER_IDS` environment variable

## Environment Variables

```bash
# Required
ADMIN_ALLOWLIST_USER_IDS=1,2  # Comma-separated list of admin user IDs

# Already used for cost tracking
ONLINE_EVAL_SAMPLE_PCT=0.05   # From Step 14
```

## Endpoints

### GET `/v1/admin/experiments`

View current experiment configuration and sampling rates.

**Response:**
```json
{
  "experiments": {
    "sonnet4_test": {
      "name": "sonnet4_test",
      "variants": [...],
      "traffic_pct": 10.0
    }
  },
  "online_eval_sample_pct": 0.05,
  "variant_counts": {}
}
```

### GET `/v1/admin/healthz`

Comprehensive health check for all system dependencies.

**Response:**
```json
{
  "status": "ok",  // or "degraded"
  "checks": {
    "db": true,
    "redis": true,
    "providers": {
      "openai": true,
      "anthropic": true,
      "together": false
    },
    "response_time_ms": 42.3
  }
}
```

**Checks:**
- ✅ Database connectivity (SELECT 1 query)
- ✅ Redis connectivity (PING)
- ✅ Provider API keys presence (not actual API calls)
- ✅ Response time

### GET `/v1/admin/costs?days=14`

Aggregate daily model costs from Redis.

**Query Parameters:**
- `days` (optional): Number of days to look back (default: 14)

**Response:**
```json
{
  "days": 14,
  "total_usd": 12.3456,
  "daily": [
    {"date": "2025-11-01", "usd": 0.8234},
    {"date": "2025-11-02", "usd": 0.9012},
    ...
  ]
}
```

## Cost Tracking

Every API request automatically tracks its cost in Redis:

1. **Cost calculated** from token usage in `assist.py`
2. **Incremented in Redis** using key pattern: `cost:YYYY-MM-DD`
3. **Prometheus gauge updated** (`cost_total_usd_today`)
4. **Aggregated by admin endpoint** for historical reporting

### Redis Keys

```
cost:2025-11-08 → 1.234567  # Today's total cost in USD
cost:2025-11-07 → 0.987654  # Yesterday's cost
```

## Metrics

**Prometheus gauge:**
```
cost_total_usd_today 1.234567
```

Available at `/v1/metrics` and exported to Grafana Cloud.

## Usage Examples

### Check System Health

```bash
curl -H "Authorization: Bearer <admin-jwt>" \
  https://your-api.com/v1/admin/healthz | jq
```

### View Experiments

```bash
curl -H "Authorization: Bearer <admin-jwt>" \
  https://your-api.com/v1/admin/experiments | jq
```

### Check Last 30 Days Costs

```bash
curl -H "Authorization: Bearer <admin-jwt>" \
  "https://your-api.com/v1/admin/costs?days=30" | jq
```

### Monitor Daily Costs in Grafana

```promql
# Today's total cost
cost_total_usd_today

# Rate of cost increase ($/hour)
rate(cost_total_usd_today[1h]) * 3600

# Alert if daily cost exceeds $10
cost_total_usd_today > 10
```

## Security

### Adding Admin Users

1. Get the user's ID from the database:
   ```sql
   SELECT id FROM users WHERE email = 'admin@example.com';
   ```

2. Add to allowlist in DigitalOcean:
   ```
   Settings → Environment Variables → ADMIN_ALLOWLIST_USER_IDS
   Value: 1,2,3
   ```

3. Redeploy to apply changes

### Removing Admin Access

Simply remove the user ID from the `ADMIN_ALLOWLIST_USER_IDS` list and redeploy.

## Implementation Details

### Cost Tracking Flow

```python
# In assist.py after each request:
cost_usd = cost_cents / 100.0

# Track in Redis
key = f"cost:{today}"
redis.incrbyfloat(key, cost_usd)

# Update Prometheus gauge
cost_total_usd_today.set(new_total)
```

### Health Check Logic

```python
status = "ok" if all([db_ok, redis_ok]) else "degraded"
```

Provider checks only verify environment variables are set, not actual API connectivity.

## Testing

### Local Testing

```bash
# Start local services
make up

# Get a JWT for an admin user (user_id=1)
# You'll need to create this user in your local DB first
export ADMIN_JWT="<your-jwt-token>"

# Test endpoints
curl -H "Authorization: Bearer $ADMIN_JWT" http://localhost:8000/v1/admin/healthz
curl -H "Authorization: Bearer $ADMIN_JWT" http://localhost:8000/v1/admin/experiments
curl -H "Authorization: Bearer $ADMIN_JWT" http://localhost:8000/v1/admin/costs
```

### Production Testing

```bash
# Using production JWT
export ADMIN_JWT="<prod-jwt>"

curl -H "Authorization: Bearer $ADMIN_JWT" \
  https://parenting-assistant-platform-39b47.ondigitalocean.app/v1/admin/healthz
```

## Monitoring Recommendations

### Grafana Dashboards

**Cost Tracking Panel:**
```promql
# Today's cumulative cost
cost_total_usd_today

# Daily cost rate ($/hour)
rate(cost_total_usd_today[1h]) * 3600

# Projected monthly cost
cost_total_usd_today * 30
```

**Health Status:**
Create alerts for:
- `status == "degraded"`
- `cost_total_usd_today > threshold`
- Slow response times (`response_time_ms > 1000`)

## Troubleshooting

**403 Forbidden on admin endpoints:**
- Check user ID is in `ADMIN_ALLOWLIST_USER_IDS`
- Verify JWT is valid and contains correct user_id

**Cost tracking not working:**
- Check Redis connectivity
- Verify `REDIS_URL` environment variable
- Check Redis for cost keys: `redis-cli GET "cost:2025-11-08"`

**Health check fails:**
- Review specific error in response (`db_error`, `redis_error`)
- Check database credentials
- Verify network connectivity

## Future Enhancements

- [ ] Add variant traffic distribution tracking
- [ ] Export cost data to S3 for long-term storage
- [ ] Add cost breakdown by user/model/endpoint
- [ ] Real-time alerting via webhooks
- [ ] A/B test statistical significance calculations
