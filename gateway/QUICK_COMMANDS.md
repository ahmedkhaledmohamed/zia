# Step 31 - Quick Command Reference

**Use this for rapid deployment verification**

---

## 🚀 Setup (One Time)

```bash
cd gateway
export AUTH_TOKEN="your-production-bearer-token"
export API_URL="https://api.parentingassistant.com"  # Your production URL
```

---

## ⚡ Quick Tests (30 seconds)

### Full Automated Test
```bash
./test_production.sh production
```
**Expected:** ✅ All critical tests passed!

---

### Health Check
```bash
curl -s "$API_URL/health" | jq .
```
**Expected:** `{"status": "healthy"}`

---

### Profile Check
```bash
curl -s "$API_URL/v1/memory/profile" \
  -H "Authorization: Bearer $AUTH_TOKEN" | jq .
```
**Expected:** JSON with `user_id`, `household`, `preferences`, `schedule`

---

### Meal Plan (Allergy Safety)
```bash
curl -s -X POST "$API_URL/v1/assist/stream" \
  -H "Authorization: Bearer $AUTH_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"goal":"dinner ideas","mode":"meals"}' | head -c 1000
```
**Watch for:** NO allergens mentioned

---

### Bedtime Routine
```bash
curl -s -X POST "$API_URL/v1/assist/stream" \
  -H "Authorization: Bearer $AUTH_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"goal":"help with bedtime","mode":"routines"}' | head -c 1000
```
**Watch for:** Bedtime timing mentioned

---

## 🔍 Quick Checks

### Check Logs (Last 100 lines)
```bash
kubectl logs -f deployment/api --tail=100
```

### Search for Errors
```bash
kubectl logs deployment/api | grep -i error | tail -20
```

### Check Step 31 Activity
```bash
kubectl logs deployment/api | grep -i "profile\|memory" | tail -30
```

---

## 🚨 Emergency Commands

### Rollback Deployment
```bash
kubectl rollout undo deployment/api
kubectl rollout status deployment/api
```

### Check Pod Status
```bash
kubectl get pods | grep api
kubectl describe pod <pod-name>
```

### Restart Pods
```bash
kubectl rollout restart deployment/api
```

---

## 📊 Database Quick Checks

```sql
-- Connect to DB
psql $DATABASE_URL

-- Profile count
SELECT COUNT(*) FROM user_profiles;

-- Recent memories
SELECT COUNT(*) FROM user_memories WHERE created_at > NOW() - INTERVAL '1 hour';

-- Recent artifacts
SELECT COUNT(*) FROM ai_artifacts WHERE created_at > NOW() - INTERVAL '1 hour';

-- Check for meal memories
SELECT COUNT(*) FROM user_memories WHERE key LIKE 'meals/%';

-- Check for routine memories
SELECT COUNT(*) FROM user_memories WHERE key LIKE 'routines/%';
```

---

## ⏰ Hourly Checklist (First Day)

```bash
# 1. Run automated test
./test_production.sh production

# 2. Check health
curl -s "$API_URL/health" | jq .

# 3. Check logs for errors
kubectl logs deployment/api --since=1h | grep -i error

# 4. Done!
```

**If all pass:** ✅ Continue monitoring

**If any fail:** 🚨 Investigate immediately

---

## 📝 Quick Notes Template

**Time:** [HH:MM]

**Test Result:** [ ] Pass [ ] Fail

**Issues:**

**Action Taken:**

---

**Keep this handy during deployment!** 🚀
