#!/usr/bin/env python3
"""Run alembic migration against the database configured by DATABASE_URL."""
import os
from pathlib import Path


def main():
    if not os.environ.get("DATABASE_URL", "").strip():
        print("DATABASE_URL must be set before running this migration.")
        return 1

    try:
        from alembic import command
        from alembic.config import Config

        # Alembic resolves its script location relative to this directory.
        os.chdir(Path(__file__).resolve().parent / "gateway")
        alembic_cfg = Config("alembic.ini")
        print("Running alembic upgrade head against the configured database...")
        command.upgrade(alembic_cfg, "head")
        print("✅ Migration completed successfully!")
    except Exception as e:
        print(f"❌ Migration failed ({type(e).__name__}); connection details withheld.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
