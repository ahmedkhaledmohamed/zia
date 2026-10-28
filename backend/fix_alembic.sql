-- Fix Alembic migration history
-- This removes the reference to the deleted migration and allows the new one to run

-- Check current version
SELECT * FROM alembic_version;

-- Delete the bad migration reference
DELETE FROM alembic_version WHERE version_num = '6cc224eaa5cf';

-- Verify it's gone
SELECT * FROM alembic_version;

-- The next deployment will run the new migration: 2025_11_04_000001
