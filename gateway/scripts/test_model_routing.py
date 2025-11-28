#!/usr/bin/env python3
"""
Production testing script for Step 38 - Model Routing & Fallbacks.

Usage:
    python test_model_routing.py --api-url https://parenting-assistant-platform-39b47.ondigitalocean.app
"""
import os
import sys
import json
import time
import asyncio
import argparse
from datetime import datetime
from typing import Dict, Any, List
import httpx
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel
from rich.live import Live
from rich.layout import Layout

console = Console()


class ModelRoutingTester:
    """Test model routing functionality in production."""

    def __init__(self, api_url: str, auth_token: str = None):
        self.api_url = api_url.rstrip('/')
        self.auth_token = auth_token
        self.results = []

    def _get_headers(self) -> Dict[str, str]:
        """Get request headers."""
        headers = {"Content-Type": "application/json"}
        if self.auth_token:
            headers["Authorization"] = f"Bearer {self.auth_token}"
        return headers

    async def test_simple_request(self) -> Dict[str, Any]:
        """Test simple complexity routing (should use cheap model)."""
        console.print("\n[bold blue]Test 1: Simple Request[/bold blue]")
        console.print("Expected: Should route to cheap model (gpt-4o-mini or equivalent)")

        payload = {
            "user_id": 1,
            "goal": "What's for dinner?",
            "mode": "meals"
        }

        start_time = time.time()
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self.api_url}/v1/assist/stream",
                json=payload,
                headers=self._get_headers()
            )

        elapsed = time.time() - start_time

        result = {
            "test": "simple_request",
            "status_code": response.status_code,
            "elapsed_seconds": round(elapsed, 2),
            "success": response.status_code == 200
        }

        if response.status_code == 200:
            # Parse SSE stream for routing metadata
            events = self._parse_sse_stream(response.text)
            result["events"] = events
            result["model_used"] = self._extract_model_from_events(events)

        console.print(f"Status: {response.status_code}")
        console.print(f"Elapsed: {elapsed:.2f}s")
        if "model_used" in result:
            console.print(f"Model: {result['model_used']}")

        return result

    async def test_complex_request(self) -> Dict[str, Any]:
        """Test complex request routing (should use powerful model)."""
        console.print("\n[bold blue]Test 2: Complex Request[/bold blue]")
        console.print("Expected: Should route to powerful model (gpt-4o or claude)")

        payload = {
            "user_id": 1,
            "goal": """Please analyze and compare different meal planning strategies for a family with young children.
            Consider nutritional balance, time constraints, budget optimization, and variety.
            Provide a comprehensive evaluation with pros and cons of each approach.""",
            "mode": "meals"
        }

        start_time = time.time()
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.api_url}/v1/assist/stream",
                json=payload,
                headers=self._get_headers()
            )

        elapsed = time.time() - start_time

        result = {
            "test": "complex_request",
            "status_code": response.status_code,
            "elapsed_seconds": round(elapsed, 2),
            "success": response.status_code == 200
        }

        if response.status_code == 200:
            events = self._parse_sse_stream(response.text)
            result["events"] = events
            result["model_used"] = self._extract_model_from_events(events)

        console.print(f"Status: {response.status_code}")
        console.print(f"Elapsed: {elapsed:.2f}s")
        if "model_used" in result:
            console.print(f"Model: {result['model_used']}")

        return result

    async def test_safety_critical(self) -> Dict[str, Any]:
        """Test safety-critical routing (allergies should trigger safety model)."""
        console.print("\n[bold blue]Test 3: Safety-Critical Request[/bold blue]")
        console.print("Expected: Should route to safety-capable model (Claude)")

        # First, create a profile with allergies
        profile_payload = {
            "user_id": 1,
            "household": {
                "adults": [{"name": "Parent", "age": 35}],
                "kids": [{"name": "Child", "age": 5}],
                "allergies": ["peanuts", "shellfish"],
                "dietary_restrictions": ["gluten-free"]
            }
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            # Update profile
            await client.post(
                f"{self.api_url}/v1/households/upsert",
                json=profile_payload,
                headers=self._get_headers()
            )

            # Test meal planning with allergies
            payload = {
                "user_id": 1,
                "goal": "Plan a week of dinners for my family",
                "mode": "meals"
            }

            start_time = time.time()
            response = await client.post(
                f"{self.api_url}/v1/assist/stream",
                json=payload,
                headers=self._get_headers()
            )

        elapsed = time.time() - start_time

        result = {
            "test": "safety_critical",
            "status_code": response.status_code,
            "elapsed_seconds": round(elapsed, 2),
            "success": response.status_code == 200
        }

        if response.status_code == 200:
            events = self._parse_sse_stream(response.text)
            result["events"] = events
            result["model_used"] = self._extract_model_from_events(events)

            # Check if allergies were mentioned
            final_text = self._get_final_text(events)
            result["mentions_allergies"] = any(
                allergy in final_text.lower()
                for allergy in ["peanut", "shellfish", "gluten"]
            )

        console.print(f"Status: {response.status_code}")
        console.print(f"Elapsed: {elapsed:.2f}s")
        if "model_used" in result:
            console.print(f"Model: {result['model_used']}")
        if "mentions_allergies" in result:
            console.print(f"Mentions allergies: {result['mentions_allergies']}")

        return result

    async def test_fallback_simulation(self) -> Dict[str, Any]:
        """Test fallback by simulating provider failure."""
        console.print("\n[bold blue]Test 4: Fallback Simulation[/bold blue]")
        console.print("Expected: Should fallback to alternative model on failure")

        # This test would need a special endpoint or flag to simulate failures
        # For now, we'll test with a very low budget to force fallback to cheaper model
        payload = {
            "user_id": 1,
            "goal": "Complex meal planning analysis",
            "mode": "meals",
            "budget_cents": 0.001  # Very low budget to force cheap model
        }

        start_time = time.time()
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self.api_url}/v1/assist/stream",
                json=payload,
                headers=self._get_headers()
            )

        elapsed = time.time() - start_time

        result = {
            "test": "fallback_simulation",
            "status_code": response.status_code,
            "elapsed_seconds": round(elapsed, 2),
            "success": response.status_code == 200
        }

        if response.status_code == 200:
            events = self._parse_sse_stream(response.text)
            result["events"] = events
            result["model_used"] = self._extract_model_from_events(events)

        console.print(f"Status: {response.status_code}")
        console.print(f"Elapsed: {elapsed:.2f}s")
        if "model_used" in result:
            console.print(f"Model: {result['model_used']}")

        return result

    async def test_provider_health(self) -> Dict[str, Any]:
        """Test provider health endpoint."""
        console.print("\n[bold blue]Test 5: Provider Health Check[/bold blue]")
        console.print("Expected: Should return health metrics for all providers")

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{self.api_url}/v1/admin/model_health",
                headers=self._get_headers()
            )

        result = {
            "test": "provider_health",
            "status_code": response.status_code,
            "success": response.status_code == 200
        }

        if response.status_code == 200:
            health_data = response.json()
            result["providers"] = health_data

            # Display health table
            table = Table(title="Provider Health Status")
            table.add_column("Provider", style="cyan")
            table.add_column("Health Score", style="green")
            table.add_column("Success Rate", style="yellow")
            table.add_column("Avg Latency", style="magenta")
            table.add_column("Circuit State", style="blue")

            for provider, metrics in health_data.items():
                table.add_row(
                    provider,
                    f"{metrics.get('health_score', 0):.2f}",
                    f"{metrics.get('success_rate', 0):.2%}",
                    f"{metrics.get('avg_latency_ms', 0):.0f}ms",
                    metrics.get('circuit_state', 'unknown')
                )

            console.print(table)

        else:
            console.print(f"[red]Health check failed: {response.status_code}[/red]")

        return result

    async def test_concurrent_requests(self) -> Dict[str, Any]:
        """Test concurrent requests to check load balancing."""
        console.print("\n[bold blue]Test 6: Concurrent Requests[/bold blue]")
        console.print("Expected: Should distribute load across providers")

        tasks = []
        for i in range(5):
            payload = {
                "user_id": 1,
                "goal": f"Quick dinner idea #{i}",
                "mode": "meals"
            }
            task = self._send_request(payload, f"request_{i}")
            tasks.append(task)

        start_time = time.time()
        results = await asyncio.gather(*tasks)
        elapsed = time.time() - start_time

        # Analyze model distribution
        models_used = {}
        for r in results:
            if "model_used" in r:
                model = r["model_used"]
                models_used[model] = models_used.get(model, 0) + 1

        result = {
            "test": "concurrent_requests",
            "total_elapsed": round(elapsed, 2),
            "requests_sent": len(tasks),
            "successful": sum(1 for r in results if r.get("success")),
            "models_distribution": models_used
        }

        console.print(f"Total elapsed: {elapsed:.2f}s")
        console.print(f"Successful: {result['successful']}/{len(tasks)}")
        console.print(f"Model distribution: {models_used}")

        return result

    async def _send_request(self, payload: Dict, request_id: str) -> Dict:
        """Send a single request."""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.api_url}/v1/assist/stream",
                    json=payload,
                    headers=self._get_headers()
                )

            result = {
                "request_id": request_id,
                "success": response.status_code == 200,
                "status_code": response.status_code
            }

            if response.status_code == 200:
                events = self._parse_sse_stream(response.text)
                result["model_used"] = self._extract_model_from_events(events)

            return result

        except Exception as e:
            return {
                "request_id": request_id,
                "success": False,
                "error": str(e)
            }

    def _parse_sse_stream(self, text: str) -> List[Dict]:
        """Parse SSE stream into events."""
        events = []
        for line in text.split('\n'):
            if line.strip().startswith('{'):
                try:
                    event = json.loads(line)
                    events.append(event)
                except json.JSONDecodeError:
                    pass
        return events

    def _extract_model_from_events(self, events: List[Dict]) -> str:
        """Extract model used from events."""
        for event in events:
            # Check for routing metadata in events
            if "data" in event and isinstance(event["data"], dict):
                if "_routing_metadata" in event["data"]:
                    return event["data"]["_routing_metadata"].get("model_used", "unknown")
                if "model" in event["data"]:
                    return event["data"]["model"]
            # Check in meta field
            if "meta" in event and isinstance(event["meta"], dict):
                if "model" in event["meta"]:
                    return event["meta"]["model"]
        return "unknown"

    def _get_final_text(self, events: List[Dict]) -> str:
        """Extract final text from events."""
        for event in reversed(events):
            if event.get("event") == "final" and "data" in event:
                if "plan_text" in event["data"]:
                    return event["data"]["plan_text"]
                if "text" in event["data"]:
                    return event["data"]["text"]
        return ""

    async def run_all_tests(self):
        """Run all tests."""
        console.print(Panel.fit(
            "[bold green]Model Routing Production Tests[/bold green]\n"
            "Testing Step 38 functionality in production",
            border_style="green"
        ))

        all_results = []

        # Run tests sequentially to avoid rate limiting
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:

            task = progress.add_task("Running tests...", total=6)

            # Test 1: Simple request
            progress.update(task, description="Testing simple request...")
            result = await self.test_simple_request()
            all_results.append(result)
            progress.advance(task)

            # Test 2: Complex request
            progress.update(task, description="Testing complex request...")
            result = await self.test_complex_request()
            all_results.append(result)
            progress.advance(task)

            # Test 3: Safety-critical
            progress.update(task, description="Testing safety-critical routing...")
            result = await self.test_safety_critical()
            all_results.append(result)
            progress.advance(task)

            # Test 4: Fallback simulation
            progress.update(task, description="Testing fallback behavior...")
            result = await self.test_fallback_simulation()
            all_results.append(result)
            progress.advance(task)

            # Test 5: Provider health
            progress.update(task, description="Checking provider health...")
            result = await self.test_provider_health()
            all_results.append(result)
            progress.advance(task)

            # Test 6: Concurrent requests
            progress.update(task, description="Testing concurrent requests...")
            result = await self.test_concurrent_requests()
            all_results.append(result)
            progress.advance(task)

        # Display summary
        console.print("\n" + "=" * 60)
        console.print(Panel.fit("[bold green]Test Summary[/bold green]", border_style="green"))

        summary_table = Table(title="Test Results")
        summary_table.add_column("Test", style="cyan")
        summary_table.add_column("Status", style="green")
        summary_table.add_column("Details", style="yellow")

        passed = 0
        failed = 0

        for result in all_results:
            test_name = result["test"]
            success = result.get("success", False)
            status = "✅ PASS" if success else "❌ FAIL"

            if success:
                passed += 1
            else:
                failed += 1

            # Build details string
            details = []
            if "model_used" in result:
                details.append(f"Model: {result['model_used']}")
            if "elapsed_seconds" in result:
                details.append(f"Time: {result['elapsed_seconds']}s")
            if "mentions_allergies" in result:
                details.append(f"Allergies: {'Yes' if result['mentions_allergies'] else 'No'}")
            if "models_distribution" in result:
                details.append(f"Models: {result['models_distribution']}")

            summary_table.add_row(
                test_name.replace("_", " ").title(),
                status,
                ", ".join(details) if details else "N/A"
            )

        console.print(summary_table)
        console.print(f"\n[bold]Total:[/bold] {passed} passed, {failed} failed")

        # Save results to file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"model_routing_test_{timestamp}.json"
        with open(filename, 'w') as f:
            json.dump(all_results, f, indent=2)
        console.print(f"\n[dim]Results saved to {filename}[/dim]")

        return all_results


async def main():
    """Main test runner."""
    parser = argparse.ArgumentParser(description="Test model routing in production")
    parser.add_argument(
        "--api-url",
        default="https://parenting-assistant-platform-39b47.ondigitalocean.app",
        help="API base URL"
    )
    parser.add_argument(
        "--auth-token",
        default=os.getenv("AUTH_TOKEN"),
        help="JWT auth token (or set AUTH_TOKEN env var)"
    )
    parser.add_argument(
        "--test",
        choices=["all", "simple", "complex", "safety", "fallback", "health", "concurrent"],
        default="all",
        help="Which test to run"
    )

    args = parser.parse_args()

    tester = ModelRoutingTester(args.api_url, args.auth_token)

    if args.test == "all":
        await tester.run_all_tests()
    elif args.test == "simple":
        await tester.test_simple_request()
    elif args.test == "complex":
        await tester.test_complex_request()
    elif args.test == "safety":
        await tester.test_safety_critical()
    elif args.test == "fallback":
        await tester.test_fallback_simulation()
    elif args.test == "health":
        await tester.test_provider_health()
    elif args.test == "concurrent":
        await tester.test_concurrent_requests()


if __name__ == "__main__":
    asyncio.run(main())