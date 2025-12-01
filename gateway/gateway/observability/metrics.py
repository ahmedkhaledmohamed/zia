"""
Prometheus metrics for monitoring AI platform performance.

Tracks:
- HTTP request latency and counts
- LLM token usage and cost
- RAG retrieval performance
- Database query performance
"""

from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST

# HTTP Metrics
http_requests_total = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status_code"]
)

http_request_duration_seconds = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency",
    ["method", "endpoint"]
)

# LLM Metrics
llm_requests_total = Counter(
    "llm_requests_total",
    "Total LLM API calls",
    ["provider", "model", "phase"]
)

llm_tokens_total = Counter(
    "llm_tokens_total",
    "Total tokens consumed",
    ["provider", "model", "token_type"]  # token_type: input, output, total
)

llm_cost_usd_total = Counter(
    "llm_cost_usd_total",
    "Total LLM cost in USD",
    ["provider", "model"]
)

llm_latency_seconds = Histogram(
    "llm_latency_seconds",
    "LLM API call latency",
    ["provider", "model"],
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0]
)

llm_errors_total = Counter(
    "llm_errors_total",
    "Total LLM errors",
    ["provider", "model", "error_type"]
)

# RAG Metrics
rag_retrieval_total = Counter(
    "rag_retrieval_total",
    "Total RAG retrievals",
    ["kind"]  # recipe, memory, etc.
)

rag_retrieval_latency_seconds = Histogram(
    "rag_retrieval_latency_seconds",
    "RAG retrieval latency",
    ["kind"],
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0]
)

rag_results_returned = Histogram(
    "rag_results_returned",
    "Number of results returned by RAG",
    ["kind"],
    buckets=[1, 5, 10, 20, 50, 100]
)

# Database Metrics
db_queries_total = Counter(
    "db_queries_total",
    "Total database queries",
    ["operation"]  # select, insert, update, delete
)

db_query_duration_seconds = Histogram(
    "db_query_duration_seconds",
    "Database query latency",
    ["operation"],
    buckets=[0.001, 0.01, 0.1, 0.5, 1.0]
)

# Agent Run Metrics
agent_runs_total = Counter(
    "agent_runs_total",
    "Total agent runs",
    ["mode", "status"]  # mode: meals/chores/routines, status: success/error
)

agent_run_duration_seconds = Histogram(
    "agent_run_duration_seconds",
    "Agent run duration",
    ["mode"],
    buckets=[0.5, 1.0, 2.0, 5.0, 10.0, 30.0]
)

# Active connections and rate limits
active_connections = Gauge(
    "active_connections",
    "Number of active HTTP connections"
)

rate_limit_hits_total = Counter(
    "rate_limit_hits_total",
    "Total rate limit rejections",
    ["endpoint"]
)

# Step 14: Experiment and Safety Metrics
experiment_assignments_total = Counter(
    "experiment_assignments_total",
    "Total experiment variant assignments",
    ["experiment", "variant"]
)

moderation_blocks_total = Counter(
    "moderation_blocks_total",
    "Total requests blocked by safety guardrails",
    ["reason"]  # medical, age_inappropriate, budget_exceeded
)

online_eval_scored_total = Counter(
    "online_eval_scored_total",
    "Total online evaluations scored",
    ["model_plan"]  # Track by planning model
)

online_eval_queue_size = Gauge(
    "online_eval_queue_size",
    "Current size of online eval queue"
)

# Step 15: Daily cost tracking
cost_total_usd_today = Gauge(
    "cost_total_usd_today",
    "Total USD model cost for today"
)

# Step 40: Onboarding and Activation Metrics
onboarding_started_total = Counter(
    "onboarding_started_total",
    "Total onboarding flows started",
    ["beta_cohort"]  # friends_family, internal, public_waitlist, unknown
)

onboarding_completed_total = Counter(
    "onboarding_completed_total",
    "Total onboarding flows completed",
    ["beta_cohort"]
)

first_plan_generated_total = Counter(
    "first_plan_generated_total",
    "Total first plans generated for new users",
    ["intent", "beta_cohort"]  # intent: meals, routines, chores
)

active_users_onboarded = Gauge(
    "active_users_onboarded",
    "Number of users who have completed onboarding"
)


def get_metrics():
    """Return Prometheus metrics in text format."""
    return generate_latest()
