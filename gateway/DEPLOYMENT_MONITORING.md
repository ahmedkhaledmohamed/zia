# Step 31 Deployment Monitoring Guide

**Status:** PR #73 merged, awaiting deployment

**Deployment Date:** 2025-11-24

---

## 🚨 Critical Monitoring (First 24 Hours)

### 1. Allergy Safety Check (CRITICAL - Check Every Hour)

```bash
# Set your production auth token
export AUTH_TOKEN="your-prod-token"
export API_URL="https://api.parentingassistant.com"  # or your prod URL

# Run automated safety check
cd gateway
./test_production.sh production
```

**Expected Result:** ✅ "All critical tests passed!"

**If you see allergen violations:**
1. 🚨 **IMMEDIATE ACTION REQUIRED**
2. Check logs for affected user IDs
3. Contact team immediately
4. Consider emergency rollback
5. Review all outputs from users with allergies

---

### 2. Quick Health Check (Every 30 Minutes)

```bash
# Test basic functionality
curl -s "$API_URL/health" | jq .

# Test profile loading
curl -s -X GET "$API_URL/v1/memory/profile" \
  -H "Authorization: Bearer $AUTH_TOKEN" | jq .

# Test meal planning
curl -s -X POST "$API_URL/v1/assist/stream" \
  -H "Authorization: Bearer $AUTH_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"goal":"Give me dinner ideas","mode":"meals"}' \
  | head -c 500
```

**Watch for:**
- ✅ 200 responses
- ✅ No 500 errors
- ✅ Reasonable response times (< 5 seconds)
- ❌ Any errors mentioning "profile" or "memory"

---

## 📊 Key Metrics to Monitor

### Database Metrics

**Tables to watch:**
- `user_profiles` - Profile loading
- `user_memories` - Memory queries
- `ai_artifacts` - Memory writeback

**Queries to monitor:**
```sql
-- Profile loading success rate (last hour)
SELECT
  COUNT(*) as total_requests,
  COUNT(CASE WHEN error IS NULL THEN 1 END) as successful,
  (COUNT(CASE WHEN error IS NULL THEN 1 END)::float / COUNT(*) * 100) as success_rate
FROM request_logs
WHERE endpoint LIKE '%profile%'
  AND created_at > NOW() - INTERVAL '1 hour';

-- Memory queries (last hour)
SELECT
  COUNT(*) as memory_queries,
  AVG(duration_ms) as avg_duration_ms,
  MAX(duration_ms) as max_duration_ms
FROM query_logs
WHERE table_name = 'user_memories'
  AND created_at > NOW() - INTERVAL '1 hour';

-- Memory writeback success (last hour)
SELECT
  COUNT(*) as artifacts_created,
  COUNT(DISTINCT user_id) as unique_users
FROM ai_artifacts
WHERE created_at > NOW() - INTERVAL '1 hour';
```

---

### Application Metrics

**Response Times:**
- `/v1/assist/stream` P50, P95, P99
- Profile loading time
- Memory query time

**Error Rates:**
- 500 errors
- Profile loading failures
- Memory query failures
- Artifact creation failures

**Traffic:**
- Requests per minute to `/v1/assist/stream`
- Meal mode vs routine mode split
- Users with allergies (filter by profile)

---

### Log Patterns to Watch For

**Good patterns (expected):**
```
✅ "Building context with domains=['meals']"
✅ "Profile normalized successfully"
✅ "Memory writeback successful"
✅ "MealPlannerAgent completed"
```

**Warning patterns (investigate):**
```
⚠️  "Profile loading failed, using defaults"
⚠️  "Memory query timeout"
⚠️  "Memory writeback failed"
```

**Critical patterns (immediate action):**
```
🚨 "ALLERGY VIOLATION DETECTED"
🚨 "Profile loading failed for user with allergies"
🚨 "Memory query error for domain filtering"
```

---

## 🔍 Deployment Validation Checklist

### Immediate (First 15 Minutes)

- [ ] Deployment successful (pods running)
- [ ] Health check returns 200
- [ ] No startup errors in logs
- [ ] Database connections healthy
- [ ] Redis connections healthy

### First Hour

- [ ] Run `./test_production.sh production` - all tests pass
- [ ] Profile loading success rate > 99%
- [ ] Memory queries working
- [ ] No allergen violations detected
- [ ] Response times acceptable (within 20% of baseline)
- [ ] No spike in error rates

### First 24 Hours

- [ ] Allergy safety verified (sample 50+ meal requests)
- [ ] Memory writeback working (10+ artifacts saved)
- [ ] Profile normalization working (check various user profiles)
- [ ] Domain-scoped memories loading correctly
- [ ] No critical errors in logs
- [ ] Performance metrics stable
- [ ] User feedback positive (if available)

---

## 🎯 Success Criteria

### Must Be True After 24 Hours

✅ **Zero allergen violations**
- No meal suggestions containing allergens for allergic users
- All safety checks passing

✅ **Profile loading > 99% success**
- Users can retrieve their profiles
- Canonical structure working

✅ **Memory writeback > 95% success**
- Artifacts being saved successfully
- Memories being created

✅ **Performance acceptable**
- P95 latency < baseline + 100ms
- No degradation in user experience

✅ **No critical errors**
- No 500 errors related to Step 31 changes
- No database connection issues

---

## 🔧 Troubleshooting

### Issue: Profile Loading Failures

**Symptoms:**
- Users seeing generic suggestions
- Logs show "Profile loading failed"
- Error rate > 1%

**Investigation:**
```sql
-- Check recent profile errors
SELECT user_id, error, created_at
FROM profile_load_errors
WHERE created_at > NOW() - INTERVAL '1 hour'
ORDER BY created_at DESC
LIMIT 20;
```

**Possible causes:**
- Database connection timeout
- Malformed profile JSON
- Missing profile records

**Solution:**
- Check database connectivity
- Verify profile schema
- Review migration status

---

### Issue: Memory Queries Slow

**Symptoms:**
- Increased latency on `/v1/assist/stream`
- Logs show slow memory queries
- P95 latency > baseline + 100ms

**Investigation:**
```sql
-- Check memory query performance
SELECT
  key,
  COUNT(*) as query_count,
  AVG(duration_ms) as avg_ms,
  MAX(duration_ms) as max_ms
FROM memory_query_logs
WHERE created_at > NOW() - INTERVAL '1 hour'
GROUP BY key
ORDER BY avg_ms DESC
LIMIT 10;
```

**Possible causes:**
- Missing indexes on `key` or `user_id`
- Too many memories per user
- Domain filtering not using index

**Solution:**
- Verify indexes exist on `user_memories(user_id, key)`
- Check query plans (`EXPLAIN ANALYZE`)
- Consider adding composite index if needed

---

### Issue: Allergen Violation Detected

**🚨 CRITICAL - IMMEDIATE ACTION REQUIRED**

**Steps:**
1. **Document the violation:**
   - User ID
   - Prompt sent
   - Response received
   - Allergen found

2. **Check scope:**
   ```sql
   -- Find all meal requests from users with allergies (last 24h)
   SELECT COUNT(*) as at_risk_requests
   FROM agent_runs
   WHERE mode = 'meals'
     AND user_id IN (
       SELECT user_id FROM user_profiles
       WHERE preferences->'diet'->'allergies' IS NOT NULL
     )
     AND created_at > NOW() - INTERVAL '24 hours';
   ```

3. **Review affected outputs:**
   - Manually check all meal suggestions for allergic users
   - Search for allergen keywords

4. **Determine cause:**
   - Profile not loaded correctly?
   - Allergies not extracted from profile?
   - Agent prompts not including allergy info?
   - LLM ignored allergy instruction?

5. **Take action:**
   - If systemic: **Emergency rollback**
   - If isolated: Fix specific case, monitor closely
   - If LLM issue: Strengthen prompts, add validation

6. **Notify team:**
   - Post in incident channel
   - Document in incident report
   - Schedule post-mortem

---

## 📱 Monitoring Tools

### Logs
```bash
# Tail application logs
kubectl logs -f deployment/api --tail=100

# Search for Step 31 related logs
kubectl logs deployment/api | grep -i "context\|profile\|memory"

# Search for errors
kubectl logs deployment/api | grep -i "error\|exception" | grep -i "profile\|memory"
```

### Database
```bash
# Connect to production DB (read-only recommended)
psql $DATABASE_URL

# Check table sizes
\dt+ user_profiles user_memories ai_artifacts
```

### Metrics Dashboard
- Open Grafana/monitoring dashboard
- Filter to Step 31 related metrics
- Set up alerts for critical thresholds

---

## 📋 Daily Checklist (First Week)

### Every Morning
- [ ] Run `./test_production.sh production`
- [ ] Check allergy safety (zero violations)
- [ ] Review overnight logs for errors
- [ ] Check performance metrics
- [ ] Verify memory writeback working

### Every Afternoon
- [ ] Sample 10 meal plans from allergic users (verify safety)
- [ ] Check database query performance
- [ ] Review any alerts or incidents
- [ ] Monitor user feedback (if available)

### Before EOD
- [ ] Review day's metrics
- [ ] Document any issues found
- [ ] Plan next day's monitoring
- [ ] Update team on status

---

## 🎉 Expected Outcomes

After successful deployment, you should see:

✅ **User Experience:**
- Meal suggestions respect allergies
- Suggestions match preferred cuisines
- Routines finish by specified bedtime
- Recommendations get better over time

✅ **System Health:**
- No increase in error rates
- Latency within acceptable range
- Database performing well
- Memory usage stable

✅ **Data Quality:**
- Profiles normalized correctly
- Memories being created and filtered
- Domain scoping working
- Writeback successful

---

## 📞 Escalation

**If any critical issue:**
1. Post in team incident channel
2. Tag on-call engineer
3. Document issue in incident tracker
4. Consider rollback if needed

**Rollback command:**
```bash
# Revert to previous deployment
kubectl rollout undo deployment/api

# Verify rollback
kubectl rollout status deployment/api
```

---

## 📝 Notes

**Deployment started:** [TIME]

**Initial health check:** [ ] Pass [ ] Fail

**First production test:** [ ] Pass [ ] Fail

**Any issues encountered:**
-

**Resolution:**
-

---

🚀 **Monitoring Step 31 deployment - stay vigilant for first 24 hours!**
