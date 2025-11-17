-- Step 17: User Profiles and Memories Migration
-- Run this against production database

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
