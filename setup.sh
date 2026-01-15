#!/bin/bash
# Setup script for ClarionChain

set -e

echo "ClarionChain Setup"
echo "=================="
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed (try v2 first, then v1)
if docker compose version &> /dev/null; then
    DOCKER_COMPOSE_CMD="docker compose"
elif command -v docker-compose &> /dev/null; then
    DOCKER_COMPOSE_CMD="docker-compose"
else
    echo "Error: Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

echo "✓ Docker and Docker Compose are installed"
echo ""

# Check if Python 3 is available for port finder
if ! command -v python3 &> /dev/null; then
    echo "Warning: Python 3 not found. Port auto-detection disabled."
    echo "Using default ports. If you encounter port conflicts, install Python 3."
    USE_PORT_FINDER=false
else
    USE_PORT_FINDER=true
fi

# Run port finder if Python is available
if [ "$USE_PORT_FINDER" = true ]; then
    echo "Checking for available ports..."
    python3 port_finder.py
    echo ""
fi

# Setup hostname access
echo "Setting up hostname access..."
./setup_hostname.sh
echo ""

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "Creating .env file from .env.example..."
    cp .env.example .env
    echo "✓ .env file created. You can edit it to customize settings."
    echo ""
fi

# Create logs directory
mkdir -p logs

echo "Starting Docker containers..."
echo ""

# Start services
$DOCKER_COMPOSE_CMD up -d

echo ""
echo "Waiting for services to be ready..."
sleep 10

# Check service status
echo ""
echo "Service Status:"
$DOCKER_COMPOSE_CMD ps

echo ""
echo "Setup complete!"
echo ""
echo "═══════════════════════════════════════════════════════════"
echo "  🎉 ClarionChain is now running!"
echo "═══════════════════════════════════════════════════════════"
echo ""

# Read port configuration if available
if [ -f .ports.json ]; then
    if command -v python3 &> /dev/null; then
        GRAFANA_PORT=$(python3 -c "import json; print(json.load(open('.ports.json'))['grafana'])" 2>/dev/null || echo "3001")
        PROMETHEUS_PORT=$(python3 -c "import json; print(json.load(open('.ports.json'))['prometheus'])" 2>/dev/null || echo "9090")
        POSTGRES_PORT=$(python3 -c "import json; print(json.load(open('.ports.json'))['postgres'])" 2>/dev/null || echo "5432")
        
        # Get nginx port
        NGINX_PORT=$(python3 -c "import json; print(json.load(open('.ports.json')).get('nginx', 80))" 2>/dev/null || echo "80")
        
        # Determine Grafana URL
        if [ "$NGINX_PORT" = "80" ]; then
            GRAFANA_URL="http://clarionchain.local"
            GRAFANA_FALLBACK="(or http://localhost)"
        else
            GRAFANA_URL="http://clarionchain.local:${NGINX_PORT}"
            GRAFANA_FALLBACK="(or http://localhost:${NGINX_PORT})"
        fi
        
        echo "📍 Service URLs:"
        echo "   ┌─────────────────────────────────────────────┐"
        echo "   │  Grafana Dashboard:                         │"
        echo "   │  → ${GRAFANA_URL}"
        echo "   │     ${GRAFANA_FALLBACK}"
        echo "   │                                             │"
        echo "   │  Prometheus:                                │"
        echo "   │  → http://localhost:${PROMETHEUS_PORT}                    │"
        echo "   │                                             │"
        echo "   │  PostgreSQL:                                │"
        echo "   │  → localhost:${POSTGRES_PORT}                    │"
        echo "   └─────────────────────────────────────────────┘"
        echo ""
    else
        echo "📍 Grafana Dashboard: http://clarionchain.local (or http://localhost)"
        echo ""
    fi
else
    echo "📍 Grafana Dashboard: http://clarionchain.local (or http://localhost)"
    echo ""
fi

echo "🔐 Grafana Login Credentials:"
echo "   Username: admin"
echo "   Password: admin"
echo ""
# Get nginx port for display
if [ -f .ports.json ] && command -v python3 &> /dev/null; then
    NGINX_PORT=$(python3 -c "import json; print(json.load(open('.ports.json')).get('nginx', 80))" 2>/dev/null || echo "80")
else
    NGINX_PORT=${NGINX_PORT:-80}
fi

if [ "$NGINX_PORT" = "80" ]; then
    GRAFANA_URL="http://clarionchain.local"
    GRAFANA_FALLBACK="(or http://localhost if .local doesn't work)"
else
    GRAFANA_URL="http://clarionchain.local:${NGINX_PORT}"
    GRAFANA_FALLBACK="(or http://localhost:${NGINX_PORT} if .local doesn't work)"
fi

echo "📊 Next Steps:"
echo "   1. Wait a few minutes for the collector to gather initial data"
echo "   2. Open Grafana in your browser: ${GRAFANA_URL}"
echo "      ${GRAFANA_FALLBACK}"
echo "   3. Navigate to Dashboards → Bitcoin Metrics Dashboard"
echo ""
echo "💡 Useful Commands:"
echo "   • View status:     ./status.sh"
echo "   • View logs:       docker-compose logs -f collector"
echo "   • Stop services:   docker-compose down"
echo ""
echo "To view logs:"
echo "  docker-compose logs -f collector"
echo ""
echo "To stop services:"
echo "  docker-compose down"
echo ""
