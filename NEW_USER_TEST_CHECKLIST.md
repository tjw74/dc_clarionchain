# New User Test Checklist

## Pre-Test Verification

### ✅ Required Files
- [x] `docker-compose.yml` - Service configuration
- [x] `Dockerfile.collector` - Data collector container
- [x] `setup.sh` - Main setup script
- [x] `cleanup.sh` - Cleanup script
- [x] `status.sh` - Status checking script
- [x] `port_finder.py` - Automatic port detection
- [x] `setup_hostname.sh` - Hostname configuration
- [x] `README.md` - Documentation
- [x] `requirements.txt` - Python dependencies
- [x] `init.sql` - Database schema

### ✅ Directory Structure
- [x] `collector/` - Data collection scripts
- [x] `grafana/` - Grafana configuration and dashboards
- [x] `nginx/` - Nginx reverse proxy config
- [x] `prometheus/` - Prometheus configuration

### ✅ Features Implemented
- [x] Automatic port conflict detection
- [x] Hostname setup (clarionchain.local)
- [x] Avahi service file creation (like Umbrel/Start9)
- [x] Docker Compose setup
- [x] Data collection from BitView API
- [x] Exchange price collection
- [x] Mempool.space integration
- [x] Grafana dashboard provisioning
- [x] Status checking script

## Test Procedure

### Step 1: Clean State
```bash
./cleanup.sh
```

**Expected:**
- All containers stopped and removed
- Volumes removed
- Config files deleted
- Clean slate

### Step 2: Fresh Install
```bash
./setup.sh
```

**Expected:**
- Docker/Compose check passes
- Port detection runs
- Hostname setup completes
- All containers start
- Service URLs displayed

### Step 3: Verify Status
```bash
./status.sh
```

**Expected:**
- Shows all running containers
- Displays correct ports
- Shows access URLs
- Login credentials displayed

### Step 4: Test Access
- Open browser to displayed URL
- Should see Grafana login page
- Login with admin/admin
- Navigate to dashboard

## Success Criteria

✅ All containers running and healthy
✅ Grafana accessible via browser
✅ Can login with admin/admin
✅ Dashboard loads (may be empty initially)
✅ Collector gathering data (check logs)
✅ Status script shows correct information

## Known Issues & Workarounds

### Issue: Port 80 in use
**Solution:** System automatically uses alternative port (8080, 8888, etc.)

### Issue: .local hostname doesn't work
**Solution:** Use `localhost:PORT` instead (always works)

### Issue: Avahi service file not created
**Solution:** Requires sudo - falls back to /etc/hosts or localhost

### Issue: Sudo required for hostname setup
**Solution:** Script provides manual instructions if sudo not available

## Ready for Test?

**Status:** ✅ **YES - READY FOR NEW USER TEST**

All components are in place:
- ✅ Scripts functional
- ✅ Documentation complete
- ✅ Features implemented
- ✅ Error handling in place
- ✅ Fallbacks configured

## Quick Test Command

```bash
# Full test sequence
./cleanup.sh && ./setup.sh && sleep 10 && ./status.sh
```

This will:
1. Clean everything
2. Fresh install
3. Wait for services to start
4. Show status
