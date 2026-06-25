"""Vercel Python runtime entry point.

Routes all requests to the FastAPI application via catch-all rewrite.
Vercel's @vercel/python runtime discovers this file and serves it as
a serverless function.

The gateway package lives at gateway/gateway/ (installed via pip install -e .
in Docker). On Vercel, we add gateway/ to sys.path so `from gateway.X`
resolves to gateway/gateway/X.
"""

import sys
import os

_gateway_dir = os.path.join(os.path.dirname(__file__), "..", "gateway")
if _gateway_dir not in sys.path:
    sys.path.insert(0, _gateway_dir)

from gateway.main import app  # noqa: E402, F401
