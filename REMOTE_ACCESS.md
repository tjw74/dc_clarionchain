# Remote Access Guide

## Accessing ClarionChain from Another Machine

When accessing the server via SSH, you need to access the service from your **local machine's browser**, not from the SSH session.

## Quick Solution

**From your local machine (not SSH), open browser to:**
```
http://192.168.1.113:8080
```

## Troubleshooting Remote Access

### Issue: Can't access from remote machine

**Check 1: Verify service is running**
```bash
# On the server (via SSH)
./status.sh
# Should show nginx running on port 8080
```

**Check 2: Test from server itself**
```bash
# On the server (via SSH)
curl http://localhost:8080
# Should return redirect to /login
```

**Check 3: Check firewall**
```bash
# On the server (via SSH)
sudo ufw status
# Or
sudo iptables -L -n | grep 8080

# If firewall is blocking, allow port 8080:
sudo ufw allow 8080/tcp
# Or for iptables:
sudo iptables -A INPUT -p tcp --dport 8080 -j ACCEPT
```

**Check 4: Verify Docker port binding**
```bash
# On the server (via SSH)
docker port dc_clarionchain_nginx
# Should show: 0.0.0.0:8080->80/tcp
```

**Check 5: Test from server's IP**
```bash
# On the server (via SSH)
# Get server IP
SERVER_IP=$(hostname -I | awk '{print $1}')
echo "Server IP: $SERVER_IP"

# Test access
curl -I http://$SERVER_IP:8080
# Should return HTTP 302 (redirect)
```

### Common Issues

#### 1. Firewall Blocking Port
**Solution:**
```bash
sudo ufw allow 8080/tcp
sudo ufw reload
```

#### 2. Docker Not Binding to All Interfaces
**Check docker-compose.yml:**
```yaml
ports:
  - "8080:80"  # Should bind to 0.0.0.0 (all interfaces)
```

If it shows `127.0.0.1:8080:80`, change to `"8080:80"`

#### 3. Network Configuration
- Ensure your local machine is on the same network
- Check if server has multiple network interfaces
- Verify router/firewall allows traffic

#### 4. Browser Cache
- Clear browser cache
- Try incognito/private mode
- Try different browser

## Access Methods

### Method 1: Direct IP Access (Recommended)
```
http://192.168.1.113:8080
```

### Method 2: SSH Tunnel (If firewall can't be changed)
```bash
# On your local machine
ssh -L 8080:localhost:8080 user@192.168.1.113

# Then access from local browser:
http://localhost:8080
```

### Method 3: Port Forwarding
If you have router access, forward external port to server:8080

## Verification Steps

1. **On server (SSH):**
   ```bash
   ./status.sh
   curl http://localhost:8080
   ```

2. **On local machine (browser):**
   - Open `http://192.168.1.113:8080`
   - Should see Grafana login page

3. **If still not working:**
   - Check firewall on server
   - Check network connectivity
   - Verify port is actually open: `telnet 192.168.1.113 8080`

## Quick Fix Script

```bash
# On server, run this to check and fix common issues:
./status.sh
sudo ufw allow 8080/tcp 2>/dev/null || echo "UFW not active"
docker port dc_clarionchain_nginx
curl -I http://localhost:8080
```
