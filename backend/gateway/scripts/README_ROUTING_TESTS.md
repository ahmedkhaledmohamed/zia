# Step 38: Model Routing Testing Guide

This guide explains how to test the Step 38 Model Routing functionality in production.

## Overview

Step 38 implements intelligent model routing with:
- Dynamic model selection based on complexity
- Provider health tracking with circuit breakers
- Automatic fallback chains
- Budget-aware routing
- Safety-critical routing for allergies

## Testing Tools

### 1. Quick Curl Tests (`test_routing_curl.sh`)

Fast bash script for basic functionality testing:

```bash
# With auth token
export AUTH_TOKEN="your-jwt-token"
./test_routing_curl.sh

# Or pass directly
./test_routing_curl.sh https://parenting-assistant-platform-39b47.ondigitalocean.app "your-jwt-token"
```

Tests:
- Simple requests → cheap models
- Complex requests → powerful models
- Safety-critical (allergies) → Claude
- Provider health checks
- Budget-limited requests
- Concurrent request handling

### 2. Comprehensive Python Tests (`test_model_routing.py`)

Full integration testing suite with detailed reporting:

```bash
# Install dependencies
pip install httpx rich

# Run all tests
export AUTH_TOKEN="your-jwt-token"
python test_model_routing.py

# Run specific test
python test_model_routing.py --test safety

# Test against local environment
python test_model_routing.py --api-url http://localhost:8000
```

Features:
- Detailed test scenarios
- Performance metrics
- Model distribution analysis
- JSON output for CI/CD
- Rich terminal UI

### 3. Real-time Monitoring (`monitor_routing.py`)

Live dashboard for monitoring routing behavior:

```bash
# Start monitoring dashboard
python monitor_routing.py

# Custom refresh rate (seconds)
python monitor_routing.py --refresh 10

# Monitor local development
python monitor_routing.py --api-url http://localhost:8000
```

Dashboard shows:
- Provider health scores
- Circuit breaker states
- Model usage statistics
- Recent requests with routing details
- Error tracking
- Success rates

## Test Scenarios

### 1. Complexity-Based Routing

Test that different complexity levels route to appropriate models:

```bash
# Simple (should use gpt-4o-mini)
curl -X POST $API_URL/v1/assist/stream \
  -H "Authorization: Bearer $AUTH_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "goal": "Quick dinner?", "mode": "meals"}'

# Complex (should use gpt-4o or claude)
curl -X POST $API_URL/v1/assist/stream \
  -H "Authorization: Bearer $AUTH_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "goal": "Analyze and compare meal strategies...", "mode": "meals"}'
```

### 2. Safety-Critical Routing

Test allergy-aware routing to safety-capable models:

```bash
# Set profile with allergies
curl -X POST $API_URL/v1/households/upsert \
  -H "Authorization: Bearer $AUTH_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 1,
    "household": {
      "allergies": ["peanuts", "shellfish"]
    }
  }'

# Should route to Claude (safety-capable)
curl -X POST $API_URL/v1/assist/stream \
  -H "Authorization: Bearer $AUTH_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "goal": "Plan family dinners", "mode": "meals"}'
```

### 3. Fallback Testing

Simulate provider failures to test fallback chains:

```bash
# Admin endpoint to simulate failures
curl -X POST $API_URL/v1/admin/test_fallback?force_provider_failure=openai \
  -H "Authorization: Bearer $AUTH_TOKEN"
```

### 4. Budget Constraints

Test budget-aware model selection:

```bash
# Very low budget (forces cheap/free models)
curl -X POST $API_URL/v1/assist/stream \
  -H "Authorization: Bearer $AUTH_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 1,
    "goal": "Complex analysis",
    "mode": "meals",
    "budget_cents": 0.001
  }'
```

### 5. Provider Health Monitoring

Check provider health and circuit breaker states:

```bash
# Get provider health metrics
curl $API_URL/v1/admin/model_health \
  -H "Authorization: Bearer $AUTH_TOKEN" | jq

# Get model usage stats
curl $API_URL/v1/admin/model_usage?hours=24 \
  -H "Authorization: Bearer $AUTH_TOKEN" | jq

# Get routing configuration
curl $API_URL/v1/admin/routing_config \
  -H "Authorization: Bearer $AUTH_TOKEN" | jq
```

## Expected Behavior

### Model Selection by Complexity

| Complexity | Primary Model | Fallback Chain |
|------------|--------------|----------------|
| Simple | gpt-4o-mini | claude-haiku → llama-3.2 |
| Medium | gpt-4o-mini | gpt-4o → claude |
| Complex | gpt-4o | claude-3.5-sonnet |
| Critical (allergies) | claude-3.5-sonnet | gpt-4o |

### Circuit Breaker States

| State | Description | Behavior |
|-------|-------------|----------|
| Closed | Normal operation | Requests allowed |
| Open | Provider failing | Requests blocked, immediate fallback |
| Half-open | Recovery testing | Limited requests to test recovery |

### Health Score Calculation

```
Health Score = (Success Rate × 0.7) + (Latency Factor × 0.3)

Where:
- Success Rate = 1 - (failed_requests / total_requests)
- Latency Factor = min(1.0, 3000ms / avg_latency_ms)
```

## Environment Variables

Configure routing behavior:

```bash
# Override default models
export MODEL_PLANNING="anthropic/claude-3-5-sonnet-latest"
export MODEL_SYNTHESIS="openai/gpt-4o-mini"

# Force routing strategy
export ROUTING_STRATEGY="quality_first"  # or fast_fallback, safety_critical

# Enable safety mode (forces Claude for all requests)
export SAFETY_MODE=true

# Circuit breaker settings
export CIRCUIT_FAILURE_THRESHOLD=5      # Failures before opening
export CIRCUIT_TIMEOUT_SECONDS=60       # Cooldown period
export CIRCUIT_HALF_OPEN_REQUESTS=3     # Test requests during recovery

# Custom routing config
export ROUTING_CONFIG_PATH="/path/to/custom_routing.json"
```

## Metrics to Monitor

### Key Performance Indicators

1. **Model Distribution**: Which models are being used most
2. **Fallback Rate**: How often fallbacks occur
3. **Provider Health**: Success rates and latencies
4. **Circuit Breaker Trips**: Frequency of circuit openings
5. **Cost per Request**: Average cost across models
6. **Response Times**: P50, P95, P99 latencies

### Alert Thresholds

- Provider health < 0.5: Investigate issues
- Circuit breaker open > 5 min: Manual intervention needed
- Fallback rate > 20%: Check primary provider
- Error rate > 5%: Review logs
- Cost per request > $0.10: Check for expensive model overuse

## Troubleshooting

### Common Issues

1. **All requests using expensive models**
   - Check `ROUTING_STRATEGY` environment variable
   - Verify complexity estimation logic
   - Review budget constraints

2. **Circuit breaker stuck open**
   - Check provider API keys
   - Verify network connectivity
   - Manually reset: `curl -X POST $API_URL/v1/admin/routing_config/reload`

3. **Allergies not triggering safety routing**
   - Verify household profile has allergies set
   - Check agent configuration requires safety check
   - Ensure safety-capable models are available

4. **High fallback rate**
   - Check provider rate limits
   - Review error logs for specific failures
   - Consider increasing timeout values

### Debug Commands

```bash
# View recent errors
curl $API_URL/v1/admin/metrics \
  -H "Authorization: Bearer $AUTH_TOKEN" | jq '.recent_errors'

# Check specific provider health
curl $API_URL/v1/admin/model_health \
  -H "Authorization: Bearer $AUTH_TOKEN" | jq '.openai'

# Force configuration reload
curl -X POST $API_URL/v1/admin/routing_config/reload \
  -H "Authorization: Bearer $AUTH_TOKEN"

# Test specific model
curl -X POST $API_URL/v1/assist/stream \
  -H "Authorization: Bearer $AUTH_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 1,
    "goal": "Test",
    "mode": "meals",
    "model_hint": "openai/gpt-4o-mini"
  }'
```

## Production Deployment Checklist

- [ ] Verify all API keys are set (OPENAI_API_KEY, ANTHROPIC_API_KEY, etc.)
- [ ] Configure admin user IDs for health endpoints
- [ ] Set appropriate rate limits per provider
- [ ] Configure budget limits for cost control
- [ ] Enable monitoring and alerting
- [ ] Test fallback chains work correctly
- [ ] Verify safety routing for allergies
- [ ] Document provider-specific quirks
- [ ] Set up cost tracking dashboard
- [ ] Create runbook for circuit breaker issues

## Next Steps

1. **A/B Testing**: Compare routing strategies
2. **Quality Scoring**: Implement feedback-based model selection
3. **Cost Optimization**: Analyze usage patterns for savings
4. **Custom Strategies**: Create agent-specific routing rules
5. **Provider Expansion**: Add more LLM providers (Cohere, AI21, etc.)