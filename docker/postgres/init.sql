-- docker/postgres/init.sql
-- Runs once on first container start (only when data volume is empty).
-- Sets up extensions needed by Django / Verse News.

CREATE EXTENSION IF NOT EXISTS "pg_trgm";    -- fast LIKE / ILIKE search
CREATE EXTENSION IF NOT EXISTS "unaccent";   -- accent-insensitive search
