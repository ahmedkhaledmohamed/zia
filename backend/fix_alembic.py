#!/usr/bin/env python3
"""
Fix Alembic migration history by removing reference to deleted migration.
Run this with: python3 fix_alembic.py
"""
import os
import psycopg

# Get database URL from environment or use the one you provided
DATABASE_URL = os.getenv("DATABASE_URL", input("Enter DATABASE_URL: "))

# Convert postgresql:// to postgresql+psycopg:// if needed
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

print(f"Connecting to database...")

# Connect using psycopg (version 3)
# Extract connection details from URL
import re
match = re.match(r'postgresql(\+psycopg)?://([^:]+):([^@]+)@([^:]+):(\d+)/([^?]+)(\?.*)?', DATABASE_URL)
if not match:
    print("ERROR: Invalid DATABASE_URL format")
    exit(1)

user = match.group(2)
password = match.group(3)
host = match.group(4)
port = match.group(5)
dbname = match.group(6)
params = match.group(7) or ""

# Build connection string
conninfo = f"host={host} port={port} dbname={dbname} user={user} password={password}"
if "sslmode=require" in params:
    conninfo += " sslmode=require"

try:
    with psycopg.connect(conninfo) as conn:
        with conn.cursor() as cur:
            # Check current version
            print("\n=== Current Alembic Versions ===")
            cur.execute("SELECT * FROM alembic_version")
            for row in cur.fetchall():
                print(f"  {row}")

            # Delete the bad migration reference
            print("\n=== Deleting bad migration reference ===")
            cur.execute("DELETE FROM alembic_version WHERE version_num = '6cc224eaa5cf'")
            deleted = cur.rowcount
            print(f"  Deleted {deleted} row(s)")

            # Commit the change
            conn.commit()

            # Verify it's gone
            print("\n=== Updated Alembic Versions ===")
            cur.execute("SELECT * FROM alembic_version")
            for row in cur.fetchall():
                print(f"  {row}")

            print("\n✅ Success! The bad migration reference has been removed.")
            print("   Trigger a new deployment in DigitalOcean to run the correct migration.")

except Exception as e:
    print(f"\n❌ Error: {e}")
    exit(1)
