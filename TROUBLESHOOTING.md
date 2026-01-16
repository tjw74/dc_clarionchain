# Troubleshooting Guide

## Quick Status Check

```bash
./status.sh
```

This shows:
- All running containers
- Configured ports
- Access URLs
- Login credentials

## Common Issues

### Grafana Connection Issues

#### Issue: "ERR_CONNECTION_REFUSED" or Can't Access Grafana

**Quick Fixes:**

1. **Check if Grafana is running:**
   ```bash
   ./status.sh
   # Or
   docker ps | grep grafana
   ```

2. **Verify the correct port:**
   ```bash
   cat .ports.json
   # The port may have changed if there was a port conflict
   ```

3. **Try these solutions:**
   - **Hard refresh browser:** `Ctrl+Shift+R` (or `Cmd+Shift+R` on Mac)
   - **Try different browser or incognito mode**
   - **Wait 10-30 seconds** for Grafana to fully start
   - **Restart container:** `docker restart dc_clarionchain_grafana`
   - **Test connectivity:** `curl http://localhost:$(cat .ports.json | grep nginx | cut -d'"' -f4)`

4. **Check for port conflicts:**
   ```bash
   sudo lsof -i :8080  # Replace with your port
   ```

5. **Restart all services:**
   ```bash
   docker compose restart
   # Or
   docker compose down && docker compose up -d
   ```

#### Issue: Port Changed After Restart
- The port finder may assign a different port if the previous one is now in use
- Always check `.ports.json` or run `./status.sh` to see current ports

#### Issue: Multiple Grafana Instances
- Check: `docker ps | grep grafana`
- Stop conflicting containers or use different ports

### Hostname Resolution (.local hostnames)

#### Why `.local` Hostnames May Not Work

The `.local` hostname uses **mDNS (Multicast DNS)** technology, also known as **Bonjour** (Apple) or **Zeroconf**.

**Required Components:**
- **Linux:** Avahi daemon must be installed and running (`systemctl status avahi-daemon`)
- **macOS:** Built-in Bonjour (usually works out of the box)
- **Windows:** Bonjour Print Services must be installed

**Why It Might Not Work:**
1. **mDNS service not running** - Avahi/Bonjour not installed or stopped
2. **Firewall blocking mDNS** - Port 5353 UDP must be open
3. **Docker containers don't advertise `.local`** - Containers typically don't broadcast hostnames
4. **Network configuration issues** - VPNs, network isolation, etc.

**Solutions:**

1. **Use `localhost` (Recommended):**
   ```
   http://localhost:8080
   ```
   - Always works, no configuration needed

2. **Add to `/etc/hosts`:**
   ```bash
   sudo sh -c 'echo "127.0.0.1 clarionchain.local" >> /etc/hosts'
   ```

3. **Check Avahi (Linux):**
   ```bash
   systemctl status avahi-daemon
   # If not running:
   sudo systemctl start avahi-daemon
   sudo systemctl enable avahi-daemon
   ```

### Remote Access Issues

#### Issue: Can't Access from Remote Machine

**Check 1: Verify service is running**
```bash
./status.sh
```

**Check 2: Test from server itself**
```bash
curl http://localhost:8080
# Should return redirect to /login
```

**Check 3: Check firewall**
```bash
# On the server
sudo ufw status
# Or
sudo iptables -L -n | grep 8080

# If firewall is blocking, allow port 8080:
sudo ufw allow 8080/tcp
```

**Check 4: Verify Docker port binding**
```bash
docker port dc_clarionchain_nginx
# Should show: 0.0.0.0:8080->80/tcp
```

**Check 5: Test from server's IP**
```bash
SERVER_IP=$(hostname -I | awk '{print $1}')
curl -I http://$SERVER_IP:8080
# Should return HTTP 302 (redirect)
```

**Access Methods:**
- **Direct IP:** `http://192.168.1.113:8080`
- **SSH Tunnel:** `ssh -L 8080:localhost:8080 user@server`
- **Port Forwarding:** Forward external port to server:8080

### Data Collection Issues

#### Issue: No Data in Dashboard

**Check 1: Verify collector is running**
```bash
docker logs dc_clarionchain_collector --tail 50
```

**Check 2: Verify BitView API is accessible**
```bash
curl -I https://bitview.space/api/vecs/ids
# Should return HTTP 200
```

**Check 3: Check database for data**
```bash
# Check metric tables
docker exec dc_clarionchain_postgres psql -U postgres -d clarionchain -c "\dt metric_*"

# Check exchange prices
docker exec dc_clarionchain_postgres psql -U postgres -d clarionchain -c "SELECT COUNT(*) FROM exchange_prices;"

# Check mempool data
docker exec dc_clarionchain_postgres psql -U postgres -d clarionchain -c "SELECT COUNT(*) FROM mempool_data;"
```

**Check 4: Wait for data collection**
- Initial data collection takes 5-10 minutes
- BitView metrics collect every hour (default)
- Exchange prices collect every 60 seconds
- Refresh dashboard after waiting

#### Issue: BitView API Returns 502/Error

**Solutions:**
1. **Wait for API to recover** - API may be temporarily down
2. **Check API status:** `curl -I https://bitview.space/api/vecs/ids`
3. **Use alternative API:** Update `BITVIEW_API_URL` in `.env`
4. **Check collector logs:** `docker logs dc_clarionchain_collector -f`

#### Issue: Exchange Price Collection Failing

**Check logs:**
```bash
docker logs dc_clarionchain_collector | grep -i "price\|exchange"
```

**Common causes:**
- API rate limiting (wait and retry)
- Network connectivity issues
- API endpoint changes

### Database Connection Issues

#### Issue: Cannot Connect to PostgreSQL

**Check 1: Verify PostgreSQL is running**
```bash
docker compose ps postgres
# Should show "Up" and "healthy"
```

**Check 2: Check database logs**
```bash
docker compose logs postgres
```

**Check 3: Test connection**
```bash
docker exec dc_clarionchain_postgres psql -U postgres -d clarionchain -c "SELECT 1;"
```

**Check 4: Verify port**
```bash
cat .ports.json | grep postgres
# Or
docker port dc_clarionchain_postgres
```

### Grafana Dashboard Issues

#### Issue: Dashboard Shows "No data"

**Check 1: Verify datasource is configured**
- Login to Grafana
- Go to Configuration → Data Sources
- Verify PostgreSQL datasource is connected
- Test connection

**Check 2: Check dashboard file**
- Verify dashboard JSON files exist in `grafana/dashboards/`
- Check JSON syntax is valid

**Check 3: Verify data exists**
```bash
# Check if metric tables have data
docker exec dc_clarionchain_postgres psql -U postgres -d clarionchain -c "SELECT COUNT(*) FROM metric_price_close;"
```

**Check 4: Wait for data**
- Initial collection takes 5-10 minutes
- Refresh dashboard after waiting

#### Issue: Legend Not Displaying

- Check dashboard JSON configuration
- Verify `options.legend` is properly configured
- Check for duplicate legend configurations

### Port Conflict Issues

#### Issue: Port Already in Use

**Solution:** The system automatically handles port conflicts:
- Port finder detects conflicts
- Automatically finds next available port
- Saves to `.ports.json` and `.env`
- All services continue to work normally

**Check current ports:**
```bash
cat .ports.json
# Or
./status.sh
```

**Manual port override:**
Edit `.env`:
```env
POSTGRES_PORT=5433
NGINX_PORT=8080
PROMETHEUS_PORT=9091
```

## Getting Help

1. **Check service status:** `./status.sh`
2. **Check logs:** `docker compose logs [service]`
3. **Verify configuration:** `cat .ports.json`
4. **Test connectivity:** `curl http://localhost:PORT`

## Service-Specific Troubleshooting

### Collector Service

```bash
# View logs
docker logs dc_clarionchain_collector -f

# Restart collector
docker restart dc_clarionchain_collector

# Test collector manually
docker exec -it dc_clarionchain_collector python -c "from collector.bitview_collector import BitViewCollector; c = BitViewCollector(); c.collect()"
```

### Grafana Service

```bash
# View logs
docker logs dc_clarionchain_grafana -f

# Restart Grafana
docker restart dc_clarionchain_grafana

# Check Grafana configuration
docker exec dc_clarionchain_grafana cat /etc/grafana/grafana.ini
```

### PostgreSQL Service

```bash
# View logs
docker logs dc_clarionchain_postgres -f

# Check database
docker exec dc_clarionchain_postgres psql -U postgres -d clarionchain -c "\dt"

# Check connection
docker exec dc_clarionchain_postgres psql -U postgres -d clarionchain -c "SELECT version();"
```

### Nginx Service

```bash
# View logs
docker logs dc_clarionchain_nginx -f

# Test nginx config
docker exec dc_clarionchain_nginx nginx -t

# Restart nginx
docker restart dc_clarionchain_nginx
```

## Complete Reset

If nothing else works, perform a complete reset:

```bash
# Stop and remove everything
./cleanup.sh

# Fresh installation
./setup.sh

# Wait for services to start
sleep 20

# Check status
./status.sh
```
