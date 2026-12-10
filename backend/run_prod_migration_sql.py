#!/usr/bin/env python3
"""Run Step 17 migration SQL directly against production database."""
import os

SQL_MIGRATION = """
-- Check if tables already exist
DO $$
BEGIN
    -- Create user_profiles table if it doesn't exist
    IF NOT EXISTS (SELECT FROM pg_tables WHERE schemaname = 'public' AND tablename = 'user_profiles') THEN
        CREATE TABLE user_profiles (
            user_id BIGINT NOT NULL,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
            consent_ai BOOLEAN DEFAULT true NOT NULL,
            consent_analytics BOOLEAN DEFAULT true NOT NULL,
            household JSONB DEFAULT '{}'::jsonb NOT NULL,
            pantry JSONB DEFAULT '{}'::jsonb NOT NULL,
            schedule JSONB DEFAULT '{}'::jsonb NOT NULL,
            preferences JSONB DEFAULT '{}'::jsonb NOT NULL,
            PRIMARY KEY (user_id)
        );
        RAISE NOTICE 'Created user_profiles table';
    ELSE
        RAISE NOTICE 'Table user_profiles already exists, skipping';
    END IF;

    -- Create user_memories table if it doesn't exist
    IF NOT EXISTS (SELECT FROM pg_tables WHERE schemaname = 'public' AND tablename = 'user_memories') THEN
        CREATE TABLE user_memories (
            id BIGSERIAL NOT NULL,
            user_id BIGINT NOT NULL,
            kind TEXT NOT NULL,
            key TEXT,
            value JSONB NOT NULL,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
            expires_at TIMESTAMP WITH TIME ZONE,
            PRIMARY KEY (id),
            FOREIGN KEY (user_id) REFERENCES user_profiles(user_id) ON DELETE CASCADE
        );
        RAISE NOTICE 'Created user_memories table';
    ELSE
        RAISE NOTICE 'Table user_memories already exists, skipping';
    END IF;

    -- Create indexes if they don't exist
    IF NOT EXISTS (SELECT FROM pg_indexes WHERE indexname = 'idx_mem_user') THEN
        CREATE INDEX idx_mem_user ON user_memories(user_id);
        RAISE NOTICE 'Created index idx_mem_user';
    END IF;

    IF NOT EXISTS (SELECT FROM pg_indexes WHERE indexname = 'idx_mem_kind') THEN
        CREATE INDEX idx_mem_kind ON user_memories(kind);
        RAISE NOTICE 'Created index idx_mem_kind';
    END IF;

    IF NOT EXISTS (SELECT FROM pg_indexes WHERE indexname = 'idx_mem_key') THEN
        CREATE INDEX idx_mem_key ON user_memories(key);
        RAISE NOTICE 'Created index idx_mem_key';
    END IF;

    IF NOT EXISTS (SELECT FROM pg_indexes WHERE indexname = 'idx_mem_exp') THEN
        CREATE INDEX idx_mem_exp ON user_memories(expires_at);
        RAISE NOTICE 'Created index idx_mem_exp';
    END IF;

    -- Create unique constraint if it doesn't exist
    IF NOT EXISTS (
        SELECT FROM pg_constraint WHERE conname = 'uq_user_memory_key'
    ) THEN
        ALTER TABLE user_memories ADD CONSTRAINT uq_user_memory_key UNIQUE (user_id, key);
        RAISE NOTICE 'Created unique constraint uq_user_memory_key';
    END IF;
END $$;

-- Create helper function
CREATE OR REPLACE FUNCTION touch_user_profile(p_user_id BIGINT) RETURNS VOID AS $$
BEGIN
  INSERT INTO user_profiles (user_id) VALUES (p_user_id)
  ON CONFLICT (user_id) DO NOTHING;
END;
$$ LANGUAGE plpgsql;

-- Update alembic version table
INSERT INTO alembic_version (version_num) VALUES ('2025_11_11_000001')
ON CONFLICT (version_num) DO NOTHING;
"""

def main():
    database_url = os.environ.get("DATABASE_URL", "").strip()
    if not database_url:
        print("DATABASE_URL must be set before running this migration.")
        return 1

    print("Connecting to production database...")

    try:
        import psycopg

        with psycopg.connect(database_url, autocommit=False) as conn:
            with conn.cursor() as cur:
                print("\nRunning migration SQL...")
                cur.execute(SQL_MIGRATION)

                # Get all notices
                for notice in conn.notices:
                    print(f"  {notice.strip()}")

                conn.commit()

                print("\n✅ Migration completed successfully!")

                # Verify tables exist
                print("\nVerifying tables...")
                cur.execute("""
                    SELECT table_name
                    FROM information_schema.tables
                    WHERE table_schema = 'public'
                    AND table_name IN ('user_profiles', 'user_memories')
                    ORDER BY table_name;
                """)
                tables = cur.fetchall()
                for table in tables:
                    print(f"  ✓ {table[0]}")

                # Verify function exists
                cur.execute("""
                    SELECT routine_name
                    FROM information_schema.routines
                    WHERE routine_schema = 'public'
                    AND routine_name = 'touch_user_profile';
                """)
                func = cur.fetchone()
                if func:
                    print(f"  ✓ {func[0]}()")

    except Exception as e:
        print(f"\n❌ Migration failed ({type(e).__name__}); connection details withheld.")
        return 1

    print("\n🎉 Production database ready for Step 17!")
    return 0

if __name__ == "__main__":
    exit(main())
