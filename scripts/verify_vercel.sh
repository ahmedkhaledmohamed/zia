#!/usr/bin/env bash
set -euo pipefail

# Vercel Migration Verification Script
# Runs 45 tests against the Vercel (or any) deployment URL

VERCEL_URL="${1:-https://parenting-assistant-api.vercel.app}"
DO_URL="https://parenting-assistant-platform-39b47.ondigitalocean.app"
COMPARE="${2:-}"

PASS=0
FAIL=0
WARN=0
RESULTS=""

# Colors
G='\033[0;32m'
R='\033[0;31m'
Y='\033[0;33m'
B='\033[0;34m'
NC='\033[0m'

# Generate JWT token
echo -e "${B}=== Generating JWT Token ===${NC}"
TOKEN=$(cd "$(dirname "$0")/../" && python3 -c "
import jwt, datetime
with open('secrets/jwt_private.pem') as f:
    key = f.read()
payload = {
    'sub': '1',
    'exp': datetime.datetime.now(datetime.UTC) + datetime.timedelta(hours=24),
    'iss': 'parenting-assistant',
    'aud': 'com.ParentingAssistant.ParentingAssistantiOS'
}
print(jwt.encode(payload, key, algorithm='RS256'))
")
echo -e "${G}Token generated (user_id=1)${NC}"
echo ""

run_test() {
    local num="$1"
    local method="$2"
    local path="$3"
    local expected_code="$4"
    local auth="${5:-no}"
    local body="${6:-}"
    local desc="${7:-$path}"

    local headers=()
    [[ "$auth" == "yes" ]] && headers+=(-H "Authorization: Bearer $TOKEN")
    [[ -n "$body" ]] && headers+=(-H "Content-Type: application/json" -d "$body")

    local start=$(python3 -c "import time; print(int(time.time()*1000))")
    local response
    response=$(curl -sL -w "\n%{http_code}" -X "$method" "${VERCEL_URL}${path}" "${headers[@]}" 2>&1)
    local end=$(python3 -c "import time; print(int(time.time()*1000))")

    local http_code=$(echo "$response" | tail -1)
    local body_preview=$(echo "$response" | head -1 | cut -c1-100)
    local elapsed=$((end - start))

    if [[ "$http_code" == "$expected_code" ]]; then
        echo -e "  ${G}PASS${NC} #${num} [${elapsed}ms] ${method} ${path} → ${http_code}"
        PASS=$((PASS + 1))
    else
        echo -e "  ${R}FAIL${NC} #${num} [${elapsed}ms] ${method} ${path} → ${http_code} (expected ${expected_code})"
        echo -e "       ${body_preview}"
        FAIL=$((FAIL + 1))
    fi
}

run_sse_test() {
    local num="$1"
    local payload="$2"
    local desc="$3"

    local start=$(python3 -c "import time; print(int(time.time()*1000))")
    local response
    response=$(curl -sN -m 60 -X POST "${VERCEL_URL}/v1/assist/stream" \
        -H "Authorization: Bearer $TOKEN" \
        -H "Content-Type: application/json" \
        -d "$payload" 2>&1)
    local end=$(python3 -c "import time; print(int(time.time()*1000))")
    local elapsed=$((end - start))

    local has_context=$(echo "$response" | grep -c '"event":"context"' || true)
    local has_token=$(echo "$response" | grep -c '"event":"token"' || true)
    local has_final=$(echo "$response" | grep -c '"event":"final"' || true)
    local has_done=$(echo "$response" | grep -c '"event":"done"' || true)
    local has_refusal=$(echo "$response" | grep -c '"event":"refusal"' || true)
    local has_error=$(echo "$response" | grep -c 'FUNCTION_INVOCATION_FAILED\|Internal Server Error' || true)

    if [[ "$has_error" -gt 0 ]]; then
        echo -e "  ${R}FAIL${NC} #${num} [${elapsed}ms] SSE ${desc} → FUNCTION_INVOCATION_FAILED"
        echo -e "       $(echo "$response" | head -3)"
        FAIL=$((FAIL + 1))
    elif [[ "$has_done" -gt 0 && "$has_token" -gt 0 ]]; then
        local token_count=$has_token
        echo -e "  ${G}PASS${NC} #${num} [${elapsed}ms] SSE ${desc} → ${token_count} tokens, done event present"
        PASS=$((PASS + 1))
    elif [[ "$has_refusal" -gt 0 ]]; then
        echo -e "  ${Y}WARN${NC} #${num} [${elapsed}ms] SSE ${desc} → safety refusal (not a Vercel issue)"
        WARN=$((WARN + 1))
    elif [[ "$has_done" -gt 0 ]]; then
        echo -e "  ${G}PASS${NC} #${num} [${elapsed}ms] SSE ${desc} → done event (0 tokens — empty response)"
        PASS=$((PASS + 1))
    else
        echo -e "  ${R}FAIL${NC} #${num} [${elapsed}ms] SSE ${desc} → missing events (context=${has_context} token=${has_token} final=${has_final} done=${has_done})"
        echo -e "       $(echo "$response" | head -3)"
        FAIL=$((FAIL + 1))
    fi
}

echo -e "${B}=== Testing: ${VERCEL_URL} ===${NC}"
echo ""

# --- Step 2: Unauthenticated ---
echo -e "${B}--- Unauthenticated Endpoints ---${NC}"
run_test 1  GET "/v1/health" 200
run_test 2  GET "/docs" 200
run_test 3  GET "/v1/metrics" 200
run_test 4  GET "/.well-known/apple-app-site-association" 200
run_test 5  GET "/support" 200
run_test 6  GET "/privacy" 200
run_test 7  GET "/v1/subscription/config" 200
run_test 8  GET "/v1/rag/search/recipes?q=pasta" 200 yes
run_test 9  GET "/v1/rag/search/knowledge?q=bedtime" 200 yes
run_test 10 GET "/v1/app-info" 200
run_test 11 GET "/v1/usage/admin/dashboard/health" 200
run_test 12 GET "/v1/usage/admin/dashboard/costs?days=7" 200
echo ""

# --- Step 3: Auth ---
echo -e "${B}--- Auth & Token Verification ---${NC}"
run_test 13 GET "/v1/memory/profile" 200 yes
run_test 14 GET "/v1/memory/profile" 401 no
run_test 15 GET "/v1/usage/summary" 200 yes
run_test 16 GET "/v1/usage/tier" 200 yes
echo ""

# --- Step 4: SSE Streaming ---
echo -e "${B}--- Core AI Streaming (SSE) ---${NC}"
run_sse_test 17 '{"goal":"suggest a quick dinner idea","mode":"meals"}' "meals"
run_sse_test 18 '{"goal":"bedtime routine for a 4 year old","mode":"routines"}' "routines"
run_sse_test 19 '{"goal":"weekly chore schedule","mode":"chores"}' "chores"
echo ""

# --- Step 5: CRUD ---
echo -e "${B}--- CRUD Endpoints ---${NC}"
run_test 20 GET "/v1/artifacts" 200 yes
run_test 21 GET "/v1/conversations/" 200 yes
run_test 22 GET "/v1/conversations/active" 200 yes  # may be 404 if none active
run_test 23 GET "/v1/routine-runs/active" 200 yes
run_test 24 GET "/v1/routine-runs/stats" 200 yes
run_test 25 GET "/v1/grocery-sessions/active" 200 yes
run_test 26 GET "/v1/grocery-sessions/stats/summary" 200 yes
run_test 27 GET "/v1/feedback/stats" 200 yes
run_test 28 GET "/v1/feedback/reason-tags" 200 yes
run_test 29 GET "/v1/suggestions" 200 yes
run_test 30 GET "/v1/knowledge/knowledge" 200 yes
echo ""

# --- Step 6: Household ---
echo -e "${B}--- Household & Sharing ---${NC}"
run_test 31 GET "/v1/households/me" 200 yes
run_test 32 GET "/v1/household/members" 200 yes
run_test 33 GET "/v1/household/status" 200 yes
echo ""

# --- Step 7: Push & Subscription ---
echo -e "${B}--- Push & Subscription ---${NC}"
run_test 34 GET "/v1/push/tokens" 200 yes
run_test 35 GET "/v1/push/preferences" 200 yes
run_test 36 GET "/v1/subscription/quota-check" 200 yes
run_test 37 GET "/v1/referral/code" 200 yes
run_test 38 GET "/v1/referral/stats" 200 yes
echo ""

# --- Step 8: Admin ---
echo -e "${B}--- Admin Endpoints ---${NC}"
run_test 39 GET "/v1/admin/experiments" 200 yes
run_test 40 GET "/v1/admin/healthz" 200 yes
run_test 41 GET "/v1/admin/costs?days=7" 200 yes
run_test 42 GET "/v1/admin/costs" 200 yes
run_test 43 GET "/v1/usage/admin/dashboard" 200
run_test 44 GET "/v1/usage/admin/dashboard/experiments" 200
echo ""

# --- Step 9: Internal ---
echo -e "${B}--- Internal / Cron ---${NC}"
run_test 45 POST "/v1/internal/process-evals" 200
echo ""

# --- Summary ---
TOTAL=$((PASS + FAIL + WARN))
echo -e "${B}========================================${NC}"
echo -e "${B}  RESULTS: ${TOTAL} tests${NC}"
echo -e "${B}========================================${NC}"
echo -e "  ${G}PASS: ${PASS}${NC}"
echo -e "  ${R}FAIL: ${FAIL}${NC}"
echo -e "  ${Y}WARN: ${WARN}${NC}"
echo ""

if [[ "$FAIL" -eq 0 ]]; then
    echo -e "${G}All tests passed. Safe to decommission DO.${NC}"
else
    echo -e "${R}${FAIL} test(s) failed. Investigate before decommissioning.${NC}"
fi

# --- Step 10: Comparative Latency (if requested) ---
if [[ "$COMPARE" == "--compare" ]]; then
    echo ""
    echo -e "${B}=== Comparative Latency: DO vs Vercel ===${NC}"
    echo ""

    for path in "/v1/health" "/v1/memory/profile" "/v1/artifacts" "/v1/admin/healthz"; do
        local_headers=""
        [[ "$path" != "/v1/health" ]] && local_headers="-H \"Authorization: Bearer $TOKEN\""

        do_time=$(curl -sL -o /dev/null -w "%{time_total}" -H "Authorization: Bearer $TOKEN" "${DO_URL}${path}" 2>&1)
        vc_time=$(curl -sL -o /dev/null -w "%{time_total}" -H "Authorization: Bearer $TOKEN" "${VERCEL_URL}${path}" 2>&1)

        do_ms=$(python3 -c "print(int(float('$do_time')*1000))")
        vc_ms=$(python3 -c "print(int(float('$vc_time')*1000))")

        if [[ $vc_ms -gt $((do_ms * 2)) ]]; then
            echo -e "  ${R}SLOW${NC} ${path}: DO=${do_ms}ms Vercel=${vc_ms}ms (>2x)"
        else
            echo -e "  ${G}OK${NC}   ${path}: DO=${do_ms}ms Vercel=${vc_ms}ms"
        fi
    done
fi
