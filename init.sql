-- Initialize database schema for Bitcoin metrics

-- Table to track collection metadata
CREATE TABLE IF NOT EXISTS collection_metadata (
    id SERIAL PRIMARY KEY,
    metric_name VARCHAR(255) NOT NULL UNIQUE,
    last_collected TIMESTAMP,
    total_records BIGINT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Index for faster lookups
CREATE INDEX IF NOT EXISTS idx_collection_metadata_metric ON collection_metadata(metric_name);
CREATE INDEX IF NOT EXISTS idx_collection_metadata_last_collected ON collection_metadata(last_collected);

-- Function to create metric tables dynamically
CREATE OR REPLACE FUNCTION create_metric_table(table_name TEXT)
RETURNS void AS $$
BEGIN
    EXECUTE format('
        CREATE TABLE IF NOT EXISTS %I (
            id SERIAL PRIMARY KEY,
            date DATE NOT NULL,
            value DOUBLE PRECISION,
            z_score_30d DOUBLE PRECISION,
            z_score_90d DOUBLE PRECISION,
            z_score_155d DOUBLE PRECISION,
            z_score_180d DOUBLE PRECISION,
            z_score_1y DOUBLE PRECISION,
            z_score_2y DOUBLE PRECISION,
            z_score_3y DOUBLE PRECISION,
            z_score_4y DOUBLE PRECISION,
            z_score_8y DOUBLE PRECISION,
            z_score_full DOUBLE PRECISION,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(date)
        );
        CREATE INDEX IF NOT EXISTS idx_%I_date ON %I(date);
    ', table_name, table_name, table_name);
END;
$$ LANGUAGE plpgsql;

-- Table for real-time exchange price data
CREATE TABLE IF NOT EXISTS exchange_prices (
    id SERIAL PRIMARY KEY,
    exchange VARCHAR(100) NOT NULL,
    symbol VARCHAR(20) NOT NULL,
    price DOUBLE PRECISION NOT NULL,
    volume_24h DOUBLE PRECISION,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(exchange, symbol, timestamp)
);

CREATE INDEX IF NOT EXISTS idx_exchange_prices_timestamp ON exchange_prices(timestamp);
CREATE INDEX IF NOT EXISTS idx_exchange_prices_exchange_symbol ON exchange_prices(exchange, symbol);

-- Table for mempool.space data
CREATE TABLE IF NOT EXISTS mempool_data (
    id SERIAL PRIMARY KEY,
    metric_type VARCHAR(100) NOT NULL,
    value JSONB NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_mempool_data_timestamp ON mempool_data(timestamp);
CREATE INDEX IF NOT EXISTS idx_mempool_data_type ON mempool_data(metric_type);

-- Table for container metadata and status
CREATE TABLE IF NOT EXISTS container_metadata (
    id SERIAL PRIMARY KEY,
    container_name VARCHAR(255) NOT NULL UNIQUE,
    service_name VARCHAR(100),
    status VARCHAR(50),
    health_status VARCHAR(50),
    image_name VARCHAR(255),
    image_tag VARCHAR(100),
    image_id VARCHAR(255),
    created_at TIMESTAMP,
    started_at TIMESTAMP,
    uptime_seconds BIGINT,
    restart_count INTEGER DEFAULT 0,
    port_mappings TEXT,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_container_metadata_name ON container_metadata(container_name);
CREATE INDEX IF NOT EXISTS idx_container_metadata_service ON container_metadata(service_name);
CREATE INDEX IF NOT EXISTS idx_container_metadata_status ON container_metadata(status);
CREATE INDEX IF NOT EXISTS idx_container_metadata_last_updated ON container_metadata(last_updated);

-- Table for container logs
CREATE TABLE IF NOT EXISTS container_logs (
    id SERIAL PRIMARY KEY,
    container_name VARCHAR(255) NOT NULL,
    log_level VARCHAR(50),
    log_message TEXT NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_container_logs_container_name ON container_logs(container_name);
CREATE INDEX IF NOT EXISTS idx_container_logs_timestamp ON container_logs(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_container_logs_level ON container_logs(log_level);

-- Enable pg_cron extension for scheduled maintenance
CREATE EXTENSION IF NOT EXISTS pg_cron;

-- Function to vacuum all user tables
CREATE OR REPLACE FUNCTION vacuum_all_tables()
RETURNS void AS $$
DECLARE
    table_record RECORD;
BEGIN
    FOR table_record IN 
        SELECT schemaname, tablename 
        FROM pg_tables 
        WHERE schemaname = 'public'
    LOOP
        EXECUTE format('VACUUM ANALYZE %I.%I', table_record.schemaname, table_record.tablename);
    END LOOP;
END;
$$ LANGUAGE plpgsql;

-- Schedule daily VACUUM ANALYZE on all tables at 2 AM
-- This prevents XID wraparound and keeps tables optimized
SELECT cron.schedule(
    'daily-vacuum-analyze',
    '0 2 * * *',
    $$SELECT vacuum_all_tables()$$
);

-- Schedule weekly VACUUM FULL on high-write tables (runs Sunday at 3 AM)
-- This reclaims disk space more aggressively on tables that accumulate data quickly
SELECT cron.schedule(
    'weekly-vacuum-full',
    '0 3 * * 0',
    $$VACUUM FULL ANALYZE exchange_prices, container_logs$$
);
