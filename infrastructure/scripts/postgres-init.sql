-- VEER AI Phase 1 PostgreSQL initialization script.
-- Runs automatically only when initializing a fresh PostgreSQL data volume.
-- Enforces UTC defaults for consistent timezone-aware timestamps.

DO $$
BEGIN
    EXECUTE format('ALTER DATABASE %I SET timezone TO %L', current_database(), 'UTC');
END
$$;
