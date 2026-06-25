"""Vercel Python runtime entry point.

Routes all requests to the FastAPI application via catch-all rewrite.
Vercel's @vercel/python runtime discovers this file and serves it as
a serverless function.
"""

import sys
import os

# Add gateway/ to Python path so `gateway.*` imports resolve
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "gateway"))

from gateway.main import app  # noqa: E402, F401
