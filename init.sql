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
