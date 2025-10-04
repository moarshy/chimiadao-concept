-- ChimiaDAO Database Initialization Script
-- Creates extensions and initial configuration for development

-- Enable required PostgreSQL extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create indexes for better performance
-- These will be created by Alembic migrations, but can be optimized here

-- Set up basic configuration
ALTER DATABASE chimiadao_dev SET timezone TO 'UTC';

-- Create a development user for testing (optional)
-- This user has limited privileges for safety
-- CREATE USER chimiadao_dev_user WITH PASSWORD 'dev_password';
-- GRANT CONNECT ON DATABASE chimiadao_dev TO chimiadao_dev_user;

-- Log initialization completion
SELECT 'ChimiaDAO database initialization completed' AS status;