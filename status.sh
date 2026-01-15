#!/bin/bash
# Status script - Shows running services and their ports

echo "ClarionChain Service Status"
echo "==========================="
echo ""

# Check if containers are running
if ! docker ps | grep -q "dc_clarionchain"; then
    echo "⚠ No ClarionChain containers are running."
    echo "   Start them with: docker-compose up -d"
    exit 1
fi

# Read port configuration if available
if [ -f .ports.json ]; then
    echo "📋 Configured Ports:"
    echo "-------------------"
    if command -v python3 &> /dev/null; then
        python3 -c "
import json
with open('.ports.json') as f:
    ports = json.load(f)
    print(f\"  PostgreSQL:  localhost:{ports['postgres']}\")
    print(f\"  Grafana:     http://localhost:{ports['grafana']}\")
    print(f\"  Prometheus:  http://localhost:{ports['prometheus']}\")
"
    else
        cat .ports.json
    fi
    echo ""
fi

# Show running containers
echo "🐳 Running Containers:"
echo "----------------------"
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}" | grep "dc_clarionchain"

echo ""
echo "🔗 Quick Access:"
echo "---------------"

# Extract ports from .ports.json or use defaults
if [ -f .ports.json ] && command -v python3 &> /dev/null; then
    NGINX_PORT=$(python3 -c "import json; print(json.load(open('.ports.json')).get('nginx', 80))" 2>/dev/null || echo "80")
    PROMETHEUS_PORT=$(python3 -c "import json; print(json.load(open('.ports.json'))['prometheus'])" 2>/dev/null || echo "9090")
    POSTGRES_PORT=$(python3 -c "import json; print(json.load(open('.ports.json'))['postgres'])" 2>/dev/null || echo "5432")
else
    NGINX_PORT=${NGINX_PORT:-80}
    PROMETHEUS_PORT=${PROMETHEUS_PORT:-9090}
    POSTGRES_PORT=${POSTGRES_PORT:-5432}
fi

# Determine Grafana URL based on nginx port
if [ "$NGINX_PORT" = "80" ]; then
    GRAFANA_URL="http://clarionchain.local (or http://localhost)"
else
    GRAFANA_URL="http://clarionchain.local:${NGINX_PORT} (or http://localhost:${NGINX_PORT})"
fi

echo "  Grafana Dashboard:  ${GRAFANA_URL}"
echo "  Prometheus:         http://localhost:${PROMETHEUS_PORT}"
echo "  PostgreSQL:         localhost:${POSTGRES_PORT}"
echo ""
echo "  Grafana Login:"
echo "    Username: admin"
echo "    Password: admin"
echo ""
