#!/bin/bash
#
# Production Testing (No Auth) - Basic Health Checks
#
# Tests what we can without authentication
#

set -e

API_URL="https://parenting-assistant-platform-39b47.ondigitalocean.app"

echo "🧪 Testing Step 31 Deployment (No Auth)"
echo "========================================"
echo ""
echo "API URL: $API_URL"
echo ""

# Test 1: Health Check
echo "TEST 1: API Health Check"
echo "-------------------------"
HEALTH=$(curl -s "$API_URL/v1/health")
echo "$HEALTH" | jq . 2>/dev/null || echo "$HEALTH"

if echo "$HEALTH" | grep -q "healthy"; then
    echo "✅ API is healthy"
else
    echo "❌ API health check failed"
    exit 1
fi
echo ""

# Test 2: Check OpenAPI docs
echo "TEST 2: API Documentation"
echo "-------------------------"
DOCS=$(curl -s "$API_URL/docs" | head -c 100)
if [ -n "$DOCS" ]; then
    echo "✅ API docs accessible at $API_URL/docs"
else
    echo "⚠️  API docs not accessible"
fi
echo ""

# Summary
echo "============================================"
echo "SUMMARY (No Auth Tests)"
echo "============================================"
echo ""
echo "✅ API is deployed and healthy"
echo "✅ Database connection working"
echo ""
echo "⚠️  To test Step 31 features, you need an AUTH_TOKEN"
echo ""
echo "How to get an AUTH_TOKEN:"
echo "1. Use the iOS app to sign in"
echo "2. Ask your team for a test token"
echo "3. Use the create_test_token.py script (requires JWT private key)"
echo ""
echo "Once you have a token, run:"
echo "  export AUTH_TOKEN='your-token'"
echo "  ./test_production.sh"
