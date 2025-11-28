#!/bin/bash
# Simple curl-based tests for Step 38 Model Routing
# Usage: ./test_routing_curl.sh [API_URL] [AUTH_TOKEN]

API_URL=${1:-"https://parenting-assistant-platform-39b47.ondigitalocean.app"}
AUTH_TOKEN=${2:-$AUTH_TOKEN}

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}=== Step 38 Model Routing Tests ===${NC}\n"

# Function to make authenticated request
make_request() {
    local endpoint=$1
    local method=${2:-GET}
    local data=${3:-""}

    if [ -n "$AUTH_TOKEN" ]; then
        if [ "$method" = "POST" ] && [ -n "$data" ]; then
            curl -s -X POST \
                -H "Authorization: Bearer $AUTH_TOKEN" \
                -H "Content-Type: application/json" \
                -d "$data" \
                "${API_URL}${endpoint}"
        else
            curl -s \
                -H "Authorization: Bearer $AUTH_TOKEN" \
                "${API_URL}${endpoint}"
        fi
    else
        if [ "$method" = "POST" ] && [ -n "$data" ]; then
            curl -s -X POST \
                -H "Content-Type: application/json" \
                -d "$data" \
                "${API_URL}${endpoint}"
        else
            curl -s "${API_URL}${endpoint}"
        fi
    fi
}

# Test 1: Simple Request (should use cheap model)
echo -e "${YELLOW}Test 1: Simple Request${NC}"
echo "Testing with: 'Quick dinner idea'"
echo "Expected: Should route to cheap model (gpt-4o-mini)"

response=$(make_request "/v1/assist/stream" "POST" '{
    "user_id": 1,
    "goal": "Quick dinner idea",
    "mode": "meals"
}')

if echo "$response" | grep -q "error"; then
    echo -e "${RED}✗ Failed${NC}"
    echo "$response" | jq -r '.error // .detail // .' 2>/dev/null || echo "$response"
else
    echo -e "${GREEN}✓ Success${NC}"
    # Try to extract model from response
    echo "$response" | grep -o '"model":"[^"]*"' | head -1 || echo "Model info not found in response"
fi
echo ""

# Test 2: Complex Request (should use powerful model)
echo -e "${YELLOW}Test 2: Complex Request${NC}"
echo "Testing with: Complex analysis prompt"
echo "Expected: Should route to powerful model (gpt-4o or claude)"

response=$(make_request "/v1/assist/stream" "POST" '{
    "user_id": 1,
    "goal": "Analyze and compare different meal planning strategies with comprehensive evaluation",
    "mode": "meals"
}')

if echo "$response" | grep -q "error"; then
    echo -e "${RED}✗ Failed${NC}"
    echo "$response" | jq -r '.error // .detail // .' 2>/dev/null || echo "$response"
else
    echo -e "${GREEN}✓ Success${NC}"
    echo "$response" | grep -o '"model":"[^"]*"' | head -1 || echo "Model info not found in response"
fi
echo ""

# Test 3: Safety-Critical Request (with allergies)
echo -e "${YELLOW}Test 3: Safety-Critical Request${NC}"
echo "Testing with: Profile containing allergies"
echo "Expected: Should route to safety-capable model (Claude)"

# First, update household with allergies
echo "Setting up profile with allergies..."
profile_response=$(make_request "/v1/households/upsert" "POST" '{
    "user_id": 1,
    "household": {
        "adults": [{"name": "Parent", "age": 35}],
        "kids": [{"name": "Child", "age": 5}],
        "allergies": ["peanuts", "shellfish"],
        "dietary_restrictions": ["gluten-free"]
    }
}')

# Then test meal planning
response=$(make_request "/v1/assist/stream" "POST" '{
    "user_id": 1,
    "goal": "Plan dinners for my family",
    "mode": "meals"
}')

if echo "$response" | grep -q "error"; then
    echo -e "${RED}✗ Failed${NC}"
    echo "$response" | jq -r '.error // .detail // .' 2>/dev/null || echo "$response"
else
    echo -e "${GREEN}✓ Success${NC}"
    # Check if response mentions allergies
    if echo "$response" | grep -qi "peanut\|shellfish\|gluten"; then
        echo -e "${GREEN}✓ Allergies mentioned in response${NC}"
    else
        echo -e "${YELLOW}⚠ Allergies not explicitly mentioned${NC}"
    fi
fi
echo ""

# Test 4: Provider Health Check
echo -e "${YELLOW}Test 4: Provider Health Check${NC}"
echo "Fetching provider health metrics..."

response=$(make_request "/v1/admin/model_health")

if echo "$response" | grep -q "error"; then
    echo -e "${RED}✗ Failed${NC}"
    echo "$response" | jq -r '.error // .detail // .' 2>/dev/null || echo "$response"
else
    echo -e "${GREEN}✓ Success${NC}"
    # Parse and display health scores
    echo "$response" | jq -r '
        to_entries[] |
        "\(.key): health=\(.value.health_score // 0), success=\(.value.success_rate // 0), circuit=\(.value.circuit_state // "unknown")"
    ' 2>/dev/null || echo "Could not parse health data"
fi
echo ""

# Test 5: Routing Configuration
echo -e "${YELLOW}Test 5: Routing Configuration${NC}"
echo "Fetching active routing configuration..."

response=$(make_request "/v1/admin/routing_config")

if echo "$response" | grep -q "error"; then
    echo -e "${RED}✗ Failed${NC}"
    echo "$response" | jq -r '.error // .detail // .' 2>/dev/null || echo "$response"
else
    echo -e "${GREEN}✓ Success${NC}"
    # Display active strategies
    echo "$response" | jq -r '
        .strategies | to_entries[] | "\(.key): \(.value.description)"
    ' 2>/dev/null || echo "Could not parse strategies"
fi
echo ""

# Test 6: Budget-Limited Request
echo -e "${YELLOW}Test 6: Budget-Limited Request${NC}"
echo "Testing with: Very low budget (should force cheap/free model)"

response=$(make_request "/v1/assist/stream" "POST" '{
    "user_id": 1,
    "goal": "Complex meal planning",
    "mode": "meals",
    "budget_cents": 0.001
}')

if echo "$response" | grep -q "error"; then
    echo -e "${RED}✗ Failed${NC}"
    echo "$response" | jq -r '.error // .detail // .' 2>/dev/null || echo "$response"
else
    echo -e "${GREEN}✓ Success${NC}"
    echo "$response" | grep -o '"model":"[^"]*"' | head -1 || echo "Model info not found"
fi
echo ""

# Test 7: Concurrent Requests (load test)
echo -e "${YELLOW}Test 7: Concurrent Requests${NC}"
echo "Sending 3 concurrent requests..."

# Send requests in background
for i in 1 2 3; do
    make_request "/v1/assist/stream" "POST" "{
        \"user_id\": 1,
        \"goal\": \"Quick dinner idea $i\",
        \"mode\": \"meals\"
    }" > /tmp/routing_test_$i.txt 2>&1 &
done

# Wait for all requests to complete
wait

# Check results
success_count=0
for i in 1 2 3; do
    if grep -q "error" /tmp/routing_test_$i.txt 2>/dev/null; then
        echo -e "Request $i: ${RED}✗ Failed${NC}"
    else
        echo -e "Request $i: ${GREEN}✓ Success${NC}"
        ((success_count++))
    fi
    rm -f /tmp/routing_test_$i.txt
done

echo "Success rate: $success_count/3"
echo ""

# Summary
echo -e "${BLUE}=== Test Summary ===${NC}"
echo "Tests completed. Check above for results."
echo ""
echo "To monitor in real-time, run:"
echo "  python scripts/monitor_routing.py --api-url $API_URL"
echo ""
echo "For detailed testing, run:"
echo "  python scripts/test_model_routing.py --api-url $API_URL"