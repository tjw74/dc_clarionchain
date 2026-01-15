# New User Test - Complete Command Sequence

## Quick Test (All at Once)

```bash
./cleanup.sh && ./setup.sh && sleep 20 && ./status.sh
```

## Step-by-Step Test

### Step 1: Clean Everything
```bash
./cleanup.sh
```

**Expected:** All containers, volumes, and config files removed

### Step 2: Verify Clean State
```bash
# Check no containers exist
docker ps -a | grep clarionchain

# Check no config files
ls -la .env .ports.json 2>&1 | grep "No such file"
```

### Step 3: Fresh Installation
```bash
./setup.sh
```

**Expected:**
- Docker/Compose check passes
- Port detection runs automatically
- Hostname setup completes
- All 5 containers start successfully
- Service URLs displayed

### Step 4: Check Status
```bash
./status.sh
```

**Expected:**
- Shows all running containers
- Displays configured ports
- Shows access URLs (local and remote)
- Login credentials

### Step 5: Wait for Initial Data Collection
```bash
# Wait 2-3 minutes for collector to start gathering data
sleep 120

# Check collector logs
docker logs dc_clarionchain_collector --tail 30
```

**Expected:** Collector should be fetching data from BitView API

### Step 6: Verify Data Collection
```bash
# Check if metric tables are being created
docker exec dc_clarionchain_postgres psql -U postgres -d clarionchain -c "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' AND table_name LIKE 'metric_%' ORDER BY table_name;"

# Check data counts (should increase over time)
docker exec dc_clarionchain_postgres psql -U postgres -d clarionchain -c "SELECT table_name, (SELECT COUNT(*) FROM information_schema.columns WHERE table_name = t.table_name) as col_count FROM information_schema.tables t WHERE table_schema = 'public' AND table_name LIKE 'metric_%' ORDER BY table_name;"
```

### Step 7: Test Local Access (from server)
```bash
# Get the nginx port
NGINX_PORT=$(python3 -c "import json; print(json.load(open('.ports.json')).get('nginx', 80))" 2>/dev/null || echo "80")

# Test access
curl -I http://localhost:${NGINX_PORT}
```

**Expected:** HTTP 302 (redirect to login)

### Step 8: Get Remote Access URL
```bash
# Get server IP
SERVER_IP=$(hostname -I | awk '{print $1}')

# Get nginx port
NGINX_PORT=$(python3 -c "import json; print(json.load(open('.ports.json')).get('nginx', 80))" 2>/dev/null || echo "80")

echo "Access Grafana at: http://${SERVER_IP}:${NGINX_PORT}"
```

### Step 9: Verify Dashboard Data (after 5-10 minutes)
```bash
# Check if data exists in metric tables
docker exec dc_clarionchain_postgres psql -U postgres -d clarionchain -c "SELECT table_name, (SELECT COUNT(*) FROM information_schema.columns WHERE table_name = t.table_name) as col_count FROM information_schema.tables t WHERE table_schema = 'public' AND table_name LIKE 'metric_%' ORDER BY table_name;"

# Check sample data
docker exec dc_clarionchain_postgres psql -U postgres -d clarionchain -c "SELECT date, value FROM metric_price_close ORDER BY date DESC LIMIT 5;"
```

## Complete Test Script

Save this as `test_new_user.sh`:

```bash
#!/bin/bash
set -e

echo "=========================================="
echo "New User Test - ClarionChain"
echo "=========================================="
echo ""

echo "Step 1: Cleaning existing installation..."
./cleanup.sh
echo ""

echo "Step 2: Fresh installation..."
./setup.sh
echo ""

echo "Step 3: Waiting for services to start..."
sleep 20
echo ""

echo "Step 4: Checking status..."
./status.sh
echo ""

echo "Step 5: Waiting for initial data collection (2 minutes)..."
sleep 120
echo ""

echo "Step 6: Checking collector status..."
docker logs dc_clarionchain_collector --tail 20
echo ""

echo "Step 7: Verifying data collection..."
docker exec dc_clarionchain_postgres psql -U postgres -d clarionchain -c "SELECT COUNT(*) as metric_tables FROM information_schema.tables WHERE table_schema = 'public' AND table_name LIKE 'metric_%';"
echo ""

echo "Step 8: Getting access URL..."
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
echo "Note: It may take 5-10 minutes for all data to be collected."
echo "      Refresh the dashboard to see data appear."
echo ""
```

Make it executable:
```bash
chmod +x test_new_user.sh
./test_new_user.sh
```

## Verification Checklist

After running the test, verify:

- [ ] All 5 containers running: `docker ps | grep clarionchain | wc -l` (should be 5)
- [ ] Nginx responding: `curl -I http://localhost:$(python3 -c "import json; print(json.load(open('.ports.json')).get('nginx', 80))")`
- [ ] Status script works: `./status.sh`
- [ ] Collector running: `docker logs dc_clarionchain_collector --tail 10`
- [ ] Metric tables being created: Check database query above
- [ ] Can access from browser: Open the remote URL
- [ ] Can login: Use admin/admin
- [ ] Dashboard loads: Should show panels (may be empty initially)
- [ ] Data appears: After 5-10 minutes, refresh dashboard

## Troubleshooting

If data doesn't appear:
1. Check collector logs: `docker logs dc_clarionchain_collector -f`
2. Verify API access: `curl -I https://bitview.space/api/vecs/ids`
3. Check database: `docker exec dc_clarionchain_postgres psql -U postgres -d clarionchain -c "\dt metric_*"`
4. Wait longer: Full collection takes 5-10 minutes for all 11 metrics
