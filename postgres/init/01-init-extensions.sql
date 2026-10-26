-- ==============================================================
-- PostgreSQL Initialization Script
-- Runs on first container startup (COPY to /docker-entrypoint-initdb.d/)
-- ==============================================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
CREATE EXTENSION IF NOT EXISTS "btree_gin";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";

-- Create read-only user for reporting/analytics
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'ibo_ts_readonly') THEN
        CREATE ROLE ibo_ts_readonly WITH LOGIN PASSWORD 'CHANGE_ME_READONLY_PASSWORD';
    END IF;
END
$$;

-- Grant read access to all tables in public schema
GRANT USAGE ON SCHEMA public TO ibo_ts_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO ibo_ts_readonly;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO ibo_ts_readonly;

-- Create monitoring user
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'ibo_ts_monitor') THEN
        CREATE ROLE ibo_ts_monitor WITH LOGIN PASSWORD 'CHANGE_ME_MONITOR_PASSWORD';
    END IF;
END
$$;

-- Grant pg_stat_statements access
GRANT pg_monitor TO ibo_ts_monitor;

-- Create indexes for performance (run after tables are created by Alembic)
-- These will be applied after Alembic migrations
-- CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_email ON users(email);
-- CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_auth_provider ON users(auth_provider);
-- CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_credentials_user_id ON user_exchange_credentials(user_id);
-- CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_subscriptions_user_id ON subscriptions(user_id);
-- CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_subscriptions_status ON subscriptions(payment_status);
-- CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_audit_logs_user_id ON vault_audit_logs(user_id);
-- CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_audit_logs_timestamp ON vault_audit_logs(timestamp DESC);
-- CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_telegram_links_user_id ON telegram_links(user_id);
-- CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_telegram_links_chat_id ON telegram_links(chat_id);

-- Set timezone
SET timezone = 'UTC';

-- Configure logging
ALTER SYSTEM SET log_min_duration_statement = 1000;  -- Log slow queries > 1s
ALTER SYSTEM SET log_statement = 'ddl';
ALTER SYSTEM SET log_connections = on;
ALTER SYSTEM SET log_disconnections = on;
ALTER SYSTEM SET log_lock_waits = on;
ALTER SYSTEM SET log_temp_files = 1024;  -- Log temp files > 1MB

-- Reload configuration
SELECT pg_reload_conf();