#!/bin/bash
# New User Test Script - Complete automated test

set -e

echo "=========================================="
echo "ClarionChain - New User Test"
echo "=========================================="
echo ""

echo "Step 1: Cleaning existing installation..."
./cleanup.sh
echo ""

echo "Step 2: Fresh installation..."
./setup.sh
echo ""

echo "Step 3: Waiting for services to start (30 seconds)..."
sleep 30
echo ""

echo "Step 4: Checking service status..."
./status.sh
echo ""

echo "Step 5: Waiting for initial data collection (2 minutes)..."
echo "   (This allows the collector to start gathering data)"
sleep 120
echo ""

echo "Step 6: Checking collector status..."
docker logs dc_clarionchain_collector --tail 30
echo ""

echo "Step 7: Verifying data collection..."
METRIC_COUNT=$(docker exec dc_clarionchain_postgres psql -U postgres -d clarionchain -t -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public' AND table_name LIKE 'metric_%';" 2>/dev/null | xargs)
echo "   Metric tables found: $METRIC_COUNT"
echo ""

if [ "$METRIC_COUNT" -gt "0" ]; then
    echo "Step 8: Checking sample data..."
    docker exec dc_clarionchain_postgres psql -U postgres -d clarionchain -c "SELECT table_name, (SELECT COUNT(*) FROM information_schema.columns WHERE table_name = t.table_name) as col_count FROM information_schema.tables t WHERE table_schema = 'public' AND table_name LIKE 'metric_%' ORDER BY table_name LIMIT 5;" 2>/dev/null
    echo ""
    
    echo "Step 9: Sample data from metric_price_close..."
    docker exec dc_clarionchain_postgres psql -U postgres -d clarionchain -c "SELECT date, value FROM metric_price_close ORDER BY date DESC LIMIT 5;" 2>/dev/null
    echo ""
fi

echo "Step 10: Getting access URL..."
SERVER_IP=$(hostname -I | awk '{print $1}')
if [ -f .ports.json ] && command -v python3 &> /dev/null; then
    NGINX_PORT=$(python3 -c "import json; print(json.load(open('.ports.json')).get('nginx', 80))" 2>/dev/null || echo "80")
else
    NGINX_PORT=80
fi

echo ""
echo "=========================================="
echo "✅ Test Complete!"
echo "=========================================="
echo ""
echo "Access Grafana at:"
echo "  → http://${SERVER_IP}:${NGINX_PORT}"
echo "  → http://localhost:${NGINX_PORT}"
echo ""
echo "Login credentials:"
echo "  Username: admin"
echo "  Password: admin"
echo ""
echo "Data Collection Status:"
echo "  Metric tables: $METRIC_COUNT"
if [ "$METRIC_COUNT" -eq "0" ]; then
    echo "  ⚠️  No metric tables yet - collection may still be in progress"
    echo "  Check logs: docker logs dc_clarionchain_collector -f"
else
    echo "  ✅ Data collection in progress"
    echo "  Full collection takes 5-10 minutes for all 11 metrics"
fi
echo ""
echo "Next Steps:"
echo "  1. Open Grafana in your browser"
echo "  2. Login with admin/admin"
echo "  3. Navigate to 'Dashboards' → 'Bitcoin Metrics Dashboard'"
echo "  4. Wait 5-10 minutes for all data to be collected"
echo "  5. Refresh the dashboard to see data appear"
echo ""
