-- Create database if not exists
-- (Usually handled by POSTGRES_DB environment variable)

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create custom functions or triggers
CREATE OR REPLACE FUNCTION update_modified_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.modified = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create initial tables (optional - Django migrations usually handle this)
-- Only use if you need tables before Django runs

-- Grant permissions
GRANT ALL PRIVILEGES ON DATABASE ecom_db TO ecom_user;