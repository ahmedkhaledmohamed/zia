"""Shared raw psycopg connection helper.

Provides a context manager that ensures connections are properly closed,
critical for serverless environments where leaked connections exhaust
the pool quickly.
"""

import os
from contextlib import contextmanager

import psycopg


def _raw_dsn() -> str:
    """Return a plain postgresql:// DSN suitable for raw psycopg."""
    dsn = os.getenv("DATABASE_URL", "postgresql://app:app@db/parenting")
    if dsn.startswith("postgresql+psycopg://"):
        dsn = dsn.replace("postgresql+psycopg://", "postgresql://", 1)
    return dsn


@contextmanager
def get_connection():
    conn = psycopg.connect(_raw_dsn(), autocommit=True)
    try:
        yield conn
    finally:
        conn.close()
