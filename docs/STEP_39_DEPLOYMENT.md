# Step 39 Deployment Checklist

## Pre-Deployment Verification ✅

### Backend Files Created/Modified:
1. ✅ `gateway/services/usage_summary.py` - Core usage aggregation service
2. ✅ `gateway/routes/usage.py` - Updated with Step 39 endpoints
3. ✅ `gateway/scripts/test_usage_api.py` - Test script

### iOS Files Created/Modified:
1. ✅ `ParentingAssistant/Models/UsageModels.swift` - Data models
2. ✅ `ParentingAssistant/Services/UsageClient.swift` - API client (fixed NSError)
3. ✅ `ParentingAssistant/Features/Settings/UsageView.swift` - UI
4. ✅ `ParentingAssistant/Features/Profile/ProfileView.swift` - Added Usage link

### Documentation:
1. ✅ `docs/STEP_39_SUMMARY.md` - Complete documentation
2. ✅ `README.md` - Updated with Step 39 features

## Deployment Steps

### 1. Backend Deployment
```bash
# Commit and push changes
cd parenting-assistant-platform
git add .
git commit -m "feat: Implement Step 39 - Usage Tracking & Pricing Model

- Add usage aggregation service with tier support
- Create /v1/usage/* API endpoints
- Track usage by intent (meals, routines, chores, generic)
- Informational tier system (not enforced)
- Add test script for verification"

git push origin main

# The DigitalOcean App Platform should auto-deploy
```

### 2. iOS Deployment
```bash
# Commit and push iOS changes
cd parenting-assistant-ios
git add .
git commit -m "feat: Add Usage & Account view for Step 39

- Create UsageView with charts and progress indicators
- Add UsageClient for API integration
- Show usage by feature breakdown
- Display tier information (informational only)
- Fix error handling to use NSError pattern"

git push origin main

# Build and deploy to TestFlight
# 1. Open Xcode
# 2. Product → Archive
# 3. Distribute to App Store Connect
# 4. Upload to TestFlight
```

## Post-Deployment Verification

### 1. Test API Endpoints
```bash
# Get a valid JWT token from iOS app (Profile → Debug → Print Auth Token)
export JWT_TOKEN="your_token_here"

# Test usage summary
curl -H "Authorization: Bearer $JWT_TOKEN" \
     -H "Accept: application/json" \
     "https://parenting-assistant-platform-39b47.ondigitalocean.app/v1/usage/summary?period_days=30"

# Test usage trends
curl -H "Authorization: Bearer $JWT_TOKEN" \
     -H "Accept: application/json" \
     "https://parenting-assistant-platform-39b47.ondigitalocean.app/v1/usage/trends?period_days=30&bucket_size_days=7"

# Test tier info
curl -H "Authorization: Bearer $JWT_TOKEN" \
     -H "Accept: application/json" \
     "https://parenting-assistant-platform-39b47.ondigitalocean.app/v1/usage/tier"
```

### 2. Run Full Test Script
```bash
cd parenting-assistant-platform/gateway/scripts
JWT_TOKEN="your_token" python test_usage_api.py
```

### 3. Verify iOS Integration
1. Update TestFlight build
2. Navigate to Profile → Usage & Account
3. Verify data loads correctly
4. Check all three period options (7, 30, 90 days)
5. Tap "View All Plans" to see tier details

## Expected Results

### API Response Example
```json
{
  "user_id": 1,
  "period_days": 30,
  "total_requests": 42,
  "total_tokens": 125000,
  "total_cost_cents": 235,
  "by_intent": {
    "meals": {"requests": 20, "tokens": 60000, "cost_cents": 120},
    "routines": {"requests": 15, "tokens": 45000, "cost_cents": 90},
    "chores": {"requests": 5, "tokens": 15000, "cost_cents": 20},
    "generic": {"requests": 2, "tokens": 5000, "cost_cents": 5}
  },
  "tier": "free",
  "tier_info": {
    "name": "free",
    "display_name": "Free Beta",
    "max_requests": 200,
    "max_cost_cents": 500,
    "description": "Free tier with generous limits during beta"
  },
  "remaining_requests": 158,
  "remaining_cost_cents": 265,
  "request_usage_percent": 21.0,
  "cost_usage_percent": 47.0,
  "first_seen": "2024-11-01T10:30:00",
  "last_seen": "2024-11-28T14:45:00"
}
```

### iOS View Should Show:
- Usage overview card with tier badge
- Progress bars for requests and budget
- Usage breakdown by feature (meals, routines, chores, chat)
- Trend chart (if data available)
- Current plan information

## Troubleshooting

### If "Not Found" Error:
1. Check deployment completed in DigitalOcean dashboard
2. Verify routes are registered in main.py
3. Check for import errors in logs

### If Authentication Errors:
1. Ensure JWT token is valid and not expired
2. Check token includes "Bearer " prefix
3. Verify auth dependencies are correctly imported

### If No Data Shows:
1. Check user has some agent_runs in database
2. Verify date filtering is working correctly
3. Check for timezone issues in date calculations

## Notes

- Tier limits are **informational only** - not enforced
- All users currently on "free" tier during beta
- Cost calculations are estimates based on token usage
- Usage data aggregated from agent_runs table

## Success Criteria

✅ API endpoints return usage data with authentication
✅ iOS app displays usage information correctly
✅ Progress indicators show correct percentages
✅ Usage by feature breakdown is accurate
✅ Tier information displayed (not enforced)
✅ No errors in production logs