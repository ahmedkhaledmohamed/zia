#!/usr/bin/env python3
"""
Real-time monitoring dashboard for model routing.

Usage:
    python monitor_routing.py --api-url https://parenting-assistant-platform-39b47.ondigitalocean.app
"""
import os
import sys
import json
import time
import asyncio
import argparse
from datetime import datetime, timedelta
from typing import Dict, Any, List
import httpx
from rich.console import Console
from rich.table import Table
from rich.layout import Layout
from rich.panel import Panel
from rich.live import Live
from rich.progress import Progress, BarColumn, TextColumn
from rich.text import Text

console = Console()


class RoutingMonitor:
    """Monitor model routing in production."""

    def __init__(self, api_url: str, auth_token: str = None):
        self.api_url = api_url.rstrip('/')
        self.auth_token = auth_token
        self.metrics = {
            "providers": {},
            "models": {},
            "requests": [],
            "errors": [],
            "last_update": None
        }

    def _get_headers(self) -> Dict[str, str]:
        """Get request headers."""
        headers = {"Content-Type": "application/json"}
        if self.auth_token:
            headers["Authorization"] = f"Bearer {self.auth_token}"
        return headers

    async def fetch_metrics(self) -> Dict[str, Any]:
        """Fetch current metrics from the API."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # Fetch provider health
                health_response = await client.get(
                    f"{self.api_url}/v1/admin/model_health",
                    headers=self._get_headers()
                )

                # Fetch recent metrics
                metrics_response = await client.get(
                    f"{self.api_url}/v1/admin/metrics",
                    headers=self._get_headers()
                )

                if health_response.status_code == 200:
                    self.metrics["providers"] = health_response.json()

                if metrics_response.status_code == 200:
                    metrics_data = metrics_response.json()
                    self.metrics["models"] = metrics_data.get("models", {})
                    self.metrics["requests"] = metrics_data.get("recent_requests", [])
                    self.metrics["errors"] = metrics_data.get("recent_errors", [])

                self.metrics["last_update"] = datetime.now()

        except Exception as e:
            console.print(f"[red]Error fetching metrics: {e}[/red]")

        return self.metrics

    def create_layout(self) -> Layout:
        """Create the dashboard layout."""
        layout = Layout()
        layout.split(
            Layout(name="header", size=3),
            Layout(name="body"),
            Layout(name="footer", size=3)
        )

        layout["body"].split_row(
            Layout(name="left"),
            Layout(name="right")
        )

        layout["left"].split(
            Layout(name="providers"),
            Layout(name="models")
        )

        layout["right"].split(
            Layout(name="requests"),
            Layout(name="errors")
        )

        return layout

    def render_header(self) -> Panel:
        """Render the header panel."""
        update_time = self.metrics.get("last_update")
        update_str = update_time.strftime("%Y-%m-%d %H:%M:%S") if update_time else "Never"

        return Panel(
            Text.from_markup(
                f"[bold blue]Model Routing Monitor[/bold blue] | "
                f"Last Update: {update_str} | "
                f"Press Ctrl+C to exit",
                justify="center"
            ),
            style="blue"
        )

    def render_providers(self) -> Panel:
        """Render provider health panel."""
        table = Table(title="Provider Health", show_header=True, header_style="bold magenta")
        table.add_column("Provider", style="cyan", width=12)
        table.add_column("Health", width=10)
        table.add_column("Success", width=10)
        table.add_column("Latency", width=10)
        table.add_column("Circuit", width=10)
        table.add_column("Requests", width=10)

        providers = self.metrics.get("providers", {})
        for provider, data in providers.items():
            health_score = data.get("health_score", 0)
            success_rate = data.get("success_rate", 0)
            avg_latency = data.get("avg_latency_ms", 0)
            circuit_state = data.get("circuit_state", "unknown")
            total_requests = data.get("total_requests", 0)

            # Color code health score
            if health_score > 0.8:
                health_color = "green"
            elif health_score > 0.5:
                health_color = "yellow"
            else:
                health_color = "red"

            # Color code circuit state
            if circuit_state == "closed":
                circuit_color = "green"
            elif circuit_state == "half-open":
                circuit_color = "yellow"
            else:
                circuit_color = "red"

            table.add_row(
                provider,
                f"[{health_color}]{health_score:.2f}[/{health_color}]",
                f"{success_rate:.1%}",
                f"{avg_latency:.0f}ms",
                f"[{circuit_color}]{circuit_state}[/{circuit_color}]",
                str(total_requests)
            )

        return Panel(table, title="Providers", style="cyan")

    def render_models(self) -> Panel:
        """Render model usage panel."""
        table = Table(title="Model Usage", show_header=True, header_style="bold magenta")
        table.add_column("Model", style="cyan", width=25)
        table.add_column("Count", width=8)
        table.add_column("Avg Cost", width=10)
        table.add_column("Avg Tokens", width=12)

        models = self.metrics.get("models", {})
        for model, data in models.items():
            count = data.get("count", 0)
            avg_cost = data.get("avg_cost_usd", 0)
            avg_tokens = data.get("avg_tokens", 0)

            table.add_row(
                model[:25],
                str(count),
                f"${avg_cost:.4f}",
                str(avg_tokens)
            )

        return Panel(table, title="Models", style="green")

    def render_requests(self) -> Panel:
        """Render recent requests panel."""
        lines = ["[bold]Recent Requests[/bold]\n"]

        requests = self.metrics.get("requests", [])
        for req in requests[-10:]:  # Last 10 requests
            agent = req.get("agent", "unknown")
            phase = req.get("phase", "unknown")
            model = req.get("model", "unknown")
            complexity = req.get("complexity", "unknown")
            latency = req.get("latency_ms", 0)
            timestamp = req.get("timestamp", "")

            # Format timestamp
            if timestamp:
                try:
                    dt = datetime.fromisoformat(timestamp)
                    time_str = dt.strftime("%H:%M:%S")
                except:
                    time_str = timestamp[:8]
            else:
                time_str = "??:??:??"

            lines.append(
                f"[dim]{time_str}[/dim] {agent}/{phase} → "
                f"[cyan]{model}[/cyan] ({complexity}) "
                f"[yellow]{latency:.0f}ms[/yellow]"
            )

        if not requests:
            lines.append("[dim]No recent requests[/dim]")

        return Panel("\n".join(lines), title="Requests", style="yellow")

    def render_errors(self) -> Panel:
        """Render recent errors panel."""
        lines = ["[bold]Recent Errors[/bold]\n"]

        errors = self.metrics.get("errors", [])
        for error in errors[-5:]:  # Last 5 errors
            provider = error.get("provider", "unknown")
            error_type = error.get("error_type", "unknown")
            message = error.get("message", "")
            timestamp = error.get("timestamp", "")

            # Format timestamp
            if timestamp:
                try:
                    dt = datetime.fromisoformat(timestamp)
                    time_str = dt.strftime("%H:%M:%S")
                except:
                    time_str = timestamp[:8]
            else:
                time_str = "??:??:??"

            # Truncate message
            if len(message) > 40:
                message = message[:37] + "..."

            lines.append(
                f"[dim]{time_str}[/dim] [red]{provider}[/red]: "
                f"{error_type} - {message}"
            )

        if not errors:
            lines.append("[green]No recent errors ✓[/green]")

        return Panel("\n".join(lines), title="Errors", style="red")

    def render_footer(self) -> Panel:
        """Render the footer panel."""
        stats = []

        # Calculate total requests
        providers = self.metrics.get("providers", {})
        total_requests = sum(p.get("total_requests", 0) for p in providers.values())
        stats.append(f"Total Requests: {total_requests}")

        # Calculate overall success rate
        total_failed = sum(p.get("failed_requests", 0) for p in providers.values())
        if total_requests > 0:
            overall_success = 1 - (total_failed / total_requests)
            stats.append(f"Success Rate: {overall_success:.1%}")

        # Count healthy providers
        healthy_providers = sum(
            1 for p in providers.values()
            if p.get("health_score", 0) > 0.5
        )
        total_providers = len(providers)
        stats.append(f"Healthy Providers: {healthy_providers}/{total_providers}")

        return Panel(
            Text(" | ".join(stats), justify="center"),
            style="dim"
        )

    async def run(self, refresh_interval: int = 5):
        """Run the monitoring dashboard."""
        layout = self.create_layout()

        with Live(layout, refresh_per_second=1, console=console) as live:
            while True:
                try:
                    # Fetch latest metrics
                    await self.fetch_metrics()

                    # Update layout
                    layout["header"].update(self.render_header())
                    layout["providers"].update(self.render_providers())
                    layout["models"].update(self.render_models())
                    layout["requests"].update(self.render_requests())
                    layout["errors"].update(self.render_errors())
                    layout["footer"].update(self.render_footer())

                    # Wait before next refresh
                    await asyncio.sleep(refresh_interval)

                except KeyboardInterrupt:
                    break
                except Exception as e:
                    console.print(f"[red]Error: {e}[/red]")
                    await asyncio.sleep(refresh_interval)

        console.print("\n[green]Monitoring stopped.[/green]")


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Monitor model routing in production")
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
        "--refresh",
        type=int,
        default=5,
        help="Refresh interval in seconds (default: 5)"
    )

    args = parser.parse_args()

    monitor = RoutingMonitor(args.api_url, args.auth_token)
    await monitor.run(args.refresh)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        console.print("\n[yellow]Monitoring interrupted by user.[/yellow]")