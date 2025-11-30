#!/usr/bin/env python3
"""
Test script for Step 39: Usage Tracking & Pricing Model

This script tests the usage summary API endpoints to ensure they properly
aggregate user data and return tier information.
"""

import os
import json
import requests
from typing import Dict, Any
from datetime import datetime, timedelta

# Configuration
BASE_URL = os.getenv("API_BASE_URL", "https://parenting-assistant-platform-39b47.ondigitalocean.app")
JWT_TOKEN = os.getenv("JWT_TOKEN", "")  # Set this to a valid JWT token for testing

# Test colors for terminal output
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"


def test_endpoint(name: str, method: str, path: str, headers: Dict[str, str], params: Dict[str, Any] = None) -> bool:
    """Test a single endpoint and return success status."""
    print(f"\nTesting: {name}")
    print(f"  Method: {method}")
    print(f"  Path: {path}")

    try:
        url = f"{BASE_URL}{path}"

        if method == "GET":
            response = requests.get(url, headers=headers, params=params, timeout=10)
        else:
            response = requests.post(url, headers=headers, json=params, timeout=10)

        print(f"  Status: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print(f"  {GREEN}✓ Success{RESET}")
            return data
        elif response.status_code == 401:
            print(f"  {YELLOW}⚠ Unauthorized - Need valid JWT token{RESET}")
            return None
        else:
            print(f"  {RED}✗ Failed: {response.text[:200]}{RESET}")
            return None

    except Exception as e:
        print(f"  {RED}✗ Error: {e}{RESET}")
        return None


def display_usage_summary(data: Dict[str, Any]):
    """Display usage summary in a readable format."""
    if not data:
        return

    print(f"\n{BLUE}=== Usage Summary ==={RESET}")
    print(f"Period: {data.get('period_days', 0)} days")
    print(f"Total Requests: {data.get('total_requests', 0)}")
    print(f"Total Tokens: {data.get('total_tokens', 0):,}")
    print(f"Total Cost: ${data.get('total_cost_cents', 0) / 100:.2f}")

    # Tier information
    tier_info = data.get('tier_info', {})
    print(f"\n{BLUE}Current Tier:{RESET} {tier_info.get('display_name', 'Unknown')}")
    print(f"  Max Requests: {tier_info.get('max_requests', 0)}")
    print(f"  Max Budget: ${tier_info.get('max_cost_cents', 0) / 100:.2f}")
    print(f"  Description: {tier_info.get('description', 'N/A')}")

    # Usage percentages
    print(f"\n{BLUE}Usage Status:{RESET}")
    request_percent = data.get('request_usage_percent', 0)
    cost_percent = data.get('cost_usage_percent', 0)

    # Color code based on usage
    req_color = RED if request_percent >= 90 else YELLOW if request_percent >= 75 else GREEN
    cost_color = RED if cost_percent >= 90 else YELLOW if cost_percent >= 75 else GREEN

    print(f"  Requests: {req_color}{request_percent:.1f}%{RESET} used")
    print(f"  Budget: {cost_color}{cost_percent:.1f}%{RESET} used")
    print(f"  Remaining Requests: {data.get('remaining_requests', 0)}")
    print(f"  Remaining Budget: ${data.get('remaining_cost_cents', 0) / 100:.2f}")

    # Usage by intent
    by_intent = data.get('by_intent', {})
    if by_intent:
        print(f"\n{BLUE}Usage by Feature:{RESET}")
        for intent, usage in sorted(by_intent.items(), key=lambda x: x[1].get('requests', 0), reverse=True):
            print(f"  {intent.capitalize()}: {usage.get('requests', 0)} requests, ${usage.get('cost_cents', 0) / 100:.2f}")

    # Activity dates
    if data.get('first_seen'):
        print(f"\n{BLUE}Activity:{RESET}")
        print(f"  First seen: {data['first_seen']}")
        print(f"  Last seen: {data.get('last_seen', 'N/A')}")


def main():
    """Run all usage API tests."""
    print(f"{BLUE}{'=' * 60}{RESET}")
    print(f"{BLUE}Step 39: Usage Tracking API Tests{RESET}")
    print(f"{BLUE}{'=' * 60}{RESET}")

    if not JWT_TOKEN:
        print(f"\n{YELLOW}⚠ Warning: No JWT_TOKEN provided{RESET}")
        print("Set JWT_TOKEN environment variable to test authenticated endpoints")
        print("Example: JWT_TOKEN='your_token_here' python test_usage_api.py")
        print("\nTesting without authentication (may fail)...")

    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json"
    }

    if JWT_TOKEN:
        headers["Authorization"] = f"Bearer {JWT_TOKEN}"

    # Test 1: Get usage summary (30 days)
    print(f"\n{BLUE}Test 1: Usage Summary (30 days){RESET}")
    summary_30 = test_endpoint(
        "GET /v1/usage/summary",
        "GET",
        "/v1/usage/summary",
        headers,
        {"period_days": 30}
    )

    if summary_30:
        display_usage_summary(summary_30)

    # Test 2: Get usage summary (7 days)
    print(f"\n{BLUE}Test 2: Usage Summary (7 days){RESET}")
    summary_7 = test_endpoint(
        "GET /v1/usage/summary",
        "GET",
        "/v1/usage/summary",
        headers,
        {"period_days": 7}
    )

    if summary_7:
        print(f"  7-day requests: {summary_7.get('total_requests', 0)}")
        print(f"  7-day cost: ${summary_7.get('total_cost_cents', 0) / 100:.2f}")

    # Test 3: Get usage trends
    print(f"\n{BLUE}Test 3: Usage Trends{RESET}")
    trends = test_endpoint(
        "GET /v1/usage/trends",
        "GET",
        "/v1/usage/trends",
        headers,
        {"period_days": 30, "bucket_size_days": 7}
    )

    if trends:
        trend_data = trends.get('trends', [])
        print(f"  Trend points: {len(trend_data)}")
        if trend_data:
            # Show last 3 data points
            print(f"\n  Recent trends (weekly buckets):")
            for point in trend_data[-3:]:
                print(f"    {point.get('date', 'N/A')}: {point.get('requests', 0)} requests, ${point.get('cost_cents', 0) / 100:.2f}")

    # Test 4: Get tier information
    print(f"\n{BLUE}Test 4: Tier Information{RESET}")
    tier_info = test_endpoint(
        "GET /v1/usage/tier",
        "GET",
        "/v1/usage/tier",
        headers
    )

    if tier_info:
        current = tier_info.get('current_tier', 'unknown')
        current_info = tier_info.get('current_tier_info', {})
        available = tier_info.get('available_tiers', {})

        print(f"  Current tier: {current}")
        print(f"  Display name: {current_info.get('display_name', 'N/A')}")
        print(f"  Available tiers: {', '.join(available.keys())}")

        if tier_info.get('note'):
            print(f"  Note: {tier_info['note']}")

    # Summary
    print(f"\n{BLUE}{'=' * 60}{RESET}")
    print(f"{BLUE}Test Summary{RESET}")
    print(f"{BLUE}{'=' * 60}{RESET}")

    tests_run = 4
    tests_passed = sum([
        1 if summary_30 else 0,
        1 if summary_7 else 0,
        1 if trends else 0,
        1 if tier_info else 0
    ])

    if tests_passed == tests_run:
        print(f"{GREEN}✓ All tests passed! ({tests_passed}/{tests_run}){RESET}")
    elif tests_passed > 0:
        print(f"{YELLOW}⚠ Partial success: {tests_passed}/{tests_run} tests passed{RESET}")
    else:
        print(f"{RED}✗ All tests failed ({tests_passed}/{tests_run}){RESET}")

    if not JWT_TOKEN:
        print(f"\n{YELLOW}Note: Tests likely failed due to missing authentication.{RESET}")
        print("Please provide a valid JWT token to test properly.")

    return tests_passed == tests_run


if __name__ == "__main__":
    import sys
    success = main()
    sys.exit(0 if success else 1)