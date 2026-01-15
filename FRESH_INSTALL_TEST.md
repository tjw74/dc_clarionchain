# Fresh Install Test Guide

This guide walks you through testing a fresh installation of ClarionChain.

## Prerequisites

- Docker and Docker Compose installed
- Python 3 (for port detection)
- Terminal access

## Step-by-Step Fresh Install

### Step 1: Clean Up Existing Installation

```bash
./cleanup.sh
```

This will:
- Stop and remove all containers
- Remove Docker volumes
- Delete configuration files (.env, .ports.json)
- Clean up logs

**Expected Output:**
```
ClarionChain Cleanup
====================

⚠ WARNING: This will remove all ClarionChain containers, volumes, and configuration!

1. Stopping and removing containers...
2. Removing orphaned containers...
3. Removing configuration files...
   ✓ Removed .env
   ✓ Removed .ports.json
4. Cleaning up logs...
   ✓ Logs cleaned

✓ Cleanup complete!
```

### Step 2: Verify Clean State

```bash
# Check no containers exist
docker ps -a | grep clarionchain
# Should return nothing

# Check no config files
ls -la .env .ports.json
# Should show "No such file"
```

### Step 3: Run Fresh Setup

```bash
./setup.sh
```

**What happens:**
1. Checks for Docker and Docker Compose
2. Automatically detects available ports
3. Sets up hostname (clarionchain.local)
4. Creates configuration files
5. Builds and starts all containers
6. Displays service URLs

**Expected Output:**
```
ClarionChain Setup
==================

✓ Docker and Docker Compose are installed

Checking for available ports...
Port Finder - Checking for available ports...

✓ Port 5432 available for postgres
✓ Port 3001 available for grafana
✓ Port 9090 available for prometheus

✓ Port configuration complete!

Setting up hostname access...
ClarionChain Hostname Setup
===========================

Detected: Linux
✓ Avahi is installed (mDNS support available)
✓ clarionchain.local already exists in /etc/hosts

✓ Hostname setup complete!

Starting Docker containers...
[Container build/start output]

📍 Service URLs:
   ┌─────────────────────────────────────────────┐
   │  Grafana Dashboard:                        │
   │  → http://clarionchain.local                │
   │     (or http://localhost)                   │
   │                                             │
   │  Prometheus:                                │
   │  → http://localhost:9090                    │
   │                                             │
   │  PostgreSQL:                                │
   │  → localhost:5432                            │
   └─────────────────────────────────────────────┘

🔐 Grafana Login Credentials:
   Username: admin
   Password: admin

📊 Next Steps:
   1. Wait a few minutes for the collector to gather initial data
   2. Open Grafana in your browser: http://clarionchain.local
      (or http://localhost if .local doesn't work)
   3. Navigate to Dashboards → Bitcoin Metrics Dashboard
```

### Step 4: Verify Services Are Running

```bash
./status.sh
```

**Expected Output:**
```
ClarionChain Service Status
===========================

📋 Configured Ports:
-------------------
  PostgreSQL:  localhost:5432
  Grafana:     http://localhost:3001
  Prometheus:  http://localhost:9090

🐳 Running Containers:
----------------------
dc_clarionchain_nginx       Up X seconds               0.0.0.0:80->80/tcp
dc_clarionchain_grafana     Up X seconds               
dc_clarionchain_prometheus  Up X seconds               
dc_clarionchain_postgres    Up X seconds (healthy)     0.0.0.0:5432->5432/tcp
dc_clarionchain_collector   Up X seconds               

🔗 Quick Access:
---------------
  Grafana Dashboard:  http://clarionchain.local
                     (or http://localhost if .local doesn't work)
  Prometheus:         http://localhost:9090
  PostgreSQL:         localhost:5432

  Grafana Login:
    Username: admin
    Password: admin
```

### Step 5: Test Access

1. **Test Grafana via hostname:**
   ```bash
   curl -I http://clarionchain.local
   # Should return HTTP 302 (redirect to login)
   ```

2. **Test Grafana via localhost:**
   ```bash
   curl -I http://localhost
   # Should return HTTP 302 (redirect to login)
   ```

3. **Open in browser:**
   - Navigate to: `http://clarionchain.local`
   - Or: `http://localhost`
   - Login with: `admin` / `admin`

### Step 6: Verify Data Collection

Wait 1-2 minutes, then check collector logs:

```bash
docker logs dc_clarionchain_collector --tail 20
```

You should see:
- BitView collection starting
- Exchange price collection
- Mempool data collection

## Troubleshooting

### Issue: Port 80 already in use

**Solution:** The nginx service needs port 80. If it's in use:
1. Stop the service using port 80, or
2. Edit `docker-compose.yml` and change nginx port mapping to `"8080:80"`

### Issue: clarionchain.local doesn't work

**Solution:** 
- Try `http://localhost` instead
- Or manually add to `/etc/hosts`: `127.0.0.1 clarionchain.local`

### Issue: Containers won't start

**Solution:**
```bash
# Check logs
docker-compose logs

# Check for port conflicts
./status.sh
```

## Success Criteria

✅ All containers running and healthy
✅ Grafana accessible at `http://clarionchain.local` or `http://localhost`
✅ Can login with admin/admin
✅ Collector is gathering data
✅ Status script shows all services

## Next Steps After Fresh Install

1. Wait 5-10 minutes for initial data collection
2. Open Grafana dashboard
3. Navigate to Dashboards → Bitcoin Metrics Dashboard
4. Verify data is appearing in charts
