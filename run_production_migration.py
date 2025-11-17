#!/usr/bin/env python3
"""Run alembic migration against production database."""
import os
import sys

# Set production DATABASE_URL
os.environ["DATABASE_URL"] = "postgresql://doadmin:AVNS_zqwxWK6VqbLkckJFtTG@db-postgresql-tor1-85565-do-user-28628500-0.g.db.ondigitalocean.com:25060/defaultdb?sslmode=require"

# Change to gateway directory where alembic.ini is located
os.chdir("/Users/ahmedm/Developer/ParentingAssistant/parenting-assistant-platform/gateway")

# Run alembic upgrade
from alembic.config import Config
from alembic import command

try:
    alembic_cfg = Config("alembic.ini")
    print("Running alembic upgrade head against production database...")
    command.upgrade(alembic_cfg, "head")
    print("✅ Migration completed successfully!")
except Exception as e:
    print(f"❌ Migration failed: {e}")
    sys.exit(1)
