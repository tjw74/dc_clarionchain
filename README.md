# ClarionChain - Bitcoin Data Collection & Visualization

A Docker-based data collection and visualization platform for Bitcoin on-chain metrics, real-time exchange prices, and mempool data.

## Features

- **BitView API Integration**: Collects Bitcoin on-chain metrics from BitView API (bitview.space)
- **Real-time Exchange Data**: Fetches price data from Binance, Coinbase, and Kraken
- **Mempool.space Integration**: Collects real-time block confirmation and mempool statistics
- **PostgreSQL Database**: Robust storage for all collected data with z-score calculations
- **Grafana Visualization**: Pre-configured dashboards for data visualization
- **Prometheus Metrics**: Real-time metrics collection and monitoring

## Quick Start

### Prerequisites

- Docker and Docker Compose installed
- Git

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd dc_clarionchain
```

2. Run the setup script (automatically detects available ports):
```bash
./setup.sh
```

The setup script will:
- Check for Docker and Docker Compose
- **Automatically find available ports** (handles port conflicts)
- Create necessary configuration files
- Start all Docker containers

**Manual setup (if you prefer):**
```bash
# Find available ports automatically
python3 port_finder.py

# Or manually configure ports in .env
cp .env.example .env
# Edit .env with your port preferences

# Start services
docker-compose up -d
```

4. Access Grafana:
   - **Primary URL**: `http://clarionchain.local` (recommended)
   - **Fallback URL**: `http://localhost` (if .local doesn't work)
   - Login with:
     - Username: `admin`
     - Password: `admin`
   - Navigate to **Dashboards** → **Bitcoin Metrics Dashboard**
   - (Optional) Set it as your home dashboard: Click the star icon to favorite it, then go to Preferences → Home Dashboard

**Note**: The setup script automatically configures the `clarionchain.local` hostname. If `.local` hostnames don't work on your system, you can always use `http://localhost`.

### Services

- **Grafana**: `http://clarionchain.local` (or `http://localhost`) - Data visualization dashboard
- **Prometheus**: `http://localhost:9090` (or check `.ports.json` for actual port) - Metrics collection
- **PostgreSQL**: `localhost:5432` (or check `.ports.json` for actual port) - Database (credentials: postgres/postgres)

**Hostname Access**: The application is accessible via `clarionchain.local` using mDNS (Bonjour/Avahi). This works automatically on macOS and most Linux distributions. If `.local` hostnames don't work, use `http://localhost` instead.

## Port Conflict Resolution

The application **automatically handles port conflicts** - no manual configuration needed!

**How it works:**
1. The `port_finder.py` script checks if default ports are available
2. If a port is in use, it automatically finds the next available port
3. Ports are saved to `.ports.json` and `.env` files
4. Docker Compose uses environment variables for dynamic port assignment

**Default Ports:**
- PostgreSQL: 5432
- Grafana: 3001
- Prometheus: 9090

**If ports are in use:**
- The system automatically finds available ports (e.g., 5433, 3002, 9091)
- Check `.ports.json` or the setup script output for actual ports used

**How to check which ports are in use:**
```bash
# Quick status check (shows all ports and URLs)
./status.sh

# Or check the port configuration file
cat .ports.json
```
- All services continue to work normally with alternative ports

**Manual port override:**
If you want to manually set ports, edit `.env`:
```env
POSTGRES_PORT=5433
GRAFANA_PORT=3002
PROMETHEUS_PORT=9091
```

## Configuration

### Environment Variables

Create a `.env` file in the project root:

```env
# BitView API URL (default: https://bitview.space)
BITVIEW_API_URL=https://bitview.space

# Collection interval in seconds (default: 3600 = 1 hour)
COLLECTION_INTERVAL=3600

# Database connection (default: postgresql://postgres:postgres@postgres:5432/clarionchain)
DB_URL=postgresql://postgres:postgres@postgres:5432/clarionchain
```

### BitView API

The collector fetches data from the BitView API. By default, it uses `https://bitview.space`. You can configure a different endpoint using the `BITVIEW_API_URL` environment variable.

**API Endpoints Used**:
- `GET /api/vecs/ids` - Discover available metrics
- `GET /api/query?index=dateindex&values={metric}&from=-{days}` - Fetch metric data

### Data Collection

The collector runs automatically and collects:

1. **BitView Metrics** (every hour by default):
   - Price, market cap, realized cap
   - Hash rate, difficulty
   - Supply metrics
   - Transaction and block data
   - And 9,000+ other on-chain metrics

2. **Exchange Prices** (every hour):
   - Binance BTC/USDT
   - Coinbase BTC/USD
   - Kraken XBT/USD

3. **Mempool Data** (every hour):
   - Current block height
   - Mempool statistics
   - Recommended fees
   - Difficulty adjustment estimates

## Database Schema

### Metric Tables

Each BitView metric gets its own table: `metric_{metric_name}`

Columns:
- `id` - Primary key
- `date` - Date of the metric
- `value` - Metric value
- `z_score_30d`, `z_score_90d`, `z_score_155d`, `z_score_180d` - Short-term z-scores
- `z_score_1y`, `z_score_2y`, `z_score_3y`, `z_score_4y`, `z_score_8y` - Medium/long-term z-scores
- `z_score_full` - Full history z-score
- `created_at` - Timestamp

### Exchange Prices

Table: `exchange_prices`

Columns:
- `id` - Primary key
- `exchange` - Exchange name (binance, coinbase, kraken)
- `symbol` - Trading pair
- `price` - Price in USD
- `volume_24h` - 24-hour volume
- `timestamp` - Collection timestamp

### Mempool Data

Table: `mempool_data`

Columns:
- `id` - Primary key
- `metric_type` - Type of metric (block_tip, mempool_stats, fees, difficulty_adjustment)
- `value` - JSONB data
- `timestamp` - Collection timestamp

## Grafana Dashboards

The default dashboard includes:

- Bitcoin Price (USD) - Real-time price from exchanges
- Market Cap - Historical market capitalization
- Hash Rate - Network hash rate over time
- Realized Cap - Realized capitalization
- Current Block Height - Latest block
- Mempool Size - Current mempool size in MB
- Recommended Fee - Current recommended transaction fee
- Exchange Prices Comparison - Multi-exchange price comparison

## Development

### Running Locally

1. Start services:
```bash
docker-compose up -d
```

2. View logs:
```bash
docker-compose logs -f collector
```

3. Stop services:
```bash
docker-compose down
```

4. Clean up (removes volumes):
```bash
docker-compose down -v
```

### Adding New Metrics

To collect additional BitView metrics, edit `collector/bitview_collector.py` and add metric names to the `essential_metrics` list.

### Custom Dashboards

Grafana dashboards are stored in `grafana/dashboards/`. You can:
- Create new dashboards in Grafana UI and export them
- Place JSON files in the `grafana/dashboards/` directory
- They will be automatically loaded by Grafana

## Troubleshooting

### Collector Not Running

Check logs:
```bash
docker-compose logs collector
```

Verify BitView API is accessible:
```bash
curl https://brk.openonchain.dev/api/vecs/ids
```

### Database Connection Issues

Verify PostgreSQL is running:
```bash
docker-compose ps postgres
```

Check database logs:
```bash
docker-compose logs postgres
```

### Grafana Not Loading Dashboard

1. Check Grafana logs:
```bash
docker-compose logs grafana
```

2. Verify datasource is configured:
   - Login to Grafana
   - Go to Configuration → Data Sources
   - Verify PostgreSQL datasource is connected

3. Check dashboard file:
   - Verify `grafana/dashboards/default.json` exists
   - Check JSON syntax is valid

## Architecture

```
┌─────────────────┐
│  BitView API    │
│  (bitview.space)│
└────────┬────────┘
         │
         ▼
┌─────────────────┐     ┌──────────────┐
│   Collector     │─────▶│  PostgreSQL  │
│   (Python)      │     │   Database   │
└────────┬────────┘     └──────┬───────┘
         │                      │
         │              ┌────────▼───────┐
         │              │    Grafana     │
         │              │  (Port 3001)   │
         │              └────────────────┘
         │
         ▼
┌─────────────────┐
│   Exchanges     │
│  (Binance, etc) │
└─────────────────┘
         │
         ▼
┌─────────────────┐
│ mempool.space   │
└─────────────────┘
```

## License

[Your License Here]

## Contributing

[Contributing Guidelines]
