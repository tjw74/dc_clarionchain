# Troubleshooting Guide

## Grafana Connection Issues

### Issue: "ERR_CONNECTION_REFUSED" on localhost:3002

**Quick Fixes:**

1. **Check if Grafana is running:**
   ```bash
   ./status.sh
   ```
   Or:
   ```bash
   docker ps | grep grafana
   ```

2. **Verify the correct port:**
   ```bash
   cat .ports.json
   ```
   The port may have changed if there was a port conflict.

3. **Try these solutions:**

   **Solution A: Hard refresh the browser**
   - Press `Ctrl+Shift+R` (or `Cmd+Shift+R` on Mac)
   - Or clear browser cache

   **Solution B: Try a different browser or incognito mode**
   - Sometimes browser extensions or cache can cause issues

   **Solution C: Wait a few seconds**
   - Grafana may need 10-30 seconds to fully start
   - Check logs: `docker logs dc_clarionchain_grafana --tail 20`

   **Solution D: Restart the container**
   ```bash
   docker restart dc_clarionchain_grafana
   # Wait 10 seconds, then try again
   ```

   **Solution E: Check if port is actually listening**
   ```bash
   curl http://localhost:3002
   # Should return HTML (302 redirect is normal)
   ```

4. **If still not working, check for port conflicts:**
   ```bash
   # See what's using the port
   sudo lsof -i :3002
   # Or
   sudo netstat -tlnp | grep 3002
   ```

5. **Restart all services:**
   ```bash
   docker-compose restart
   # Or
   docker-compose down && docker-compose up -d
   ```

### Common Issues

**Issue: Port changed after restart**
- The port finder may assign a different port if the previous one is now in use
- Always check `.ports.json` or run `./status.sh` to see current ports

**Issue: Multiple Grafana instances**
- If you have other Grafana containers running, they might conflict
- Check: `docker ps | grep grafana`
- Stop conflicting containers or use different ports

**Issue: Firewall blocking**
- If on Linux, check firewall rules
- Docker should handle port mapping automatically

### Getting Help

1. Check service status: `./status.sh`
2. Check logs: `docker logs dc_clarionchain_grafana`
3. Verify port configuration: `cat .ports.json`
4. Test connectivity: `curl http://localhost:$(cat .ports.json | grep grafana | cut -d'"' -f4)`
