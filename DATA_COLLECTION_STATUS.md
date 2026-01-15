# Data Collection Status

## Current Situation

**BitView API is down/unavailable:**
- URL: `https://brk.openonchain.dev`
- Status: HTTP 502 (Bad Gateway)
- Impact: Cannot collect Bitcoin on-chain metrics

**What's Working:**
- ✅ Exchange price collection (2 records in database)
- ✅ Mempool data collection (should be working)
- ✅ Database is ready
- ✅ Collector service is running

**What's Not Working:**
- ❌ BitView API connection (502 error)
- ❌ No metric tables created (depends on BitView API)
- ❌ Dashboard shows "No data" (no metrics to display)

## Why No Data in Dashboard

The dashboard queries tables like:
- `metric_market_cap`
- `metric_hash_rate`
- `metric_realized_cap`
- etc.

These tables are created by the BitView collector when it successfully fetches data. Since the API is returning 502, no tables are created, so the dashboard shows "No data".

## Solutions

### Option 1: Wait for API to Come Back Online

The BitView API may be temporarily down. The collector will automatically retry on the next cycle (default: every hour).

**Check API status:**
```bash
curl -I https://brk.openonchain.dev/api/vecs/ids
```

### Option 2: Use Alternative BitView API

If you have access to another BitView instance, update the API URL:

```bash
# Edit .env file
BITVIEW_API_URL=https://your-bitview-instance.com
```

Then restart the collector:
```bash
docker restart dc_clarionchain_collector
```

### Option 3: Test with Exchange/Mempool Data

While waiting for BitView API, you can verify the system works with exchange and mempool data:

```bash
# Check exchange prices
docker exec dc_clarionchain_postgres psql -U postgres -d clarionchain -c "SELECT * FROM exchange_prices ORDER BY timestamp DESC LIMIT 5;"

# Check mempool data
docker exec dc_clarionchain_postgres psql -U postgres -d clarionchain -c "SELECT * FROM mempool_data ORDER BY timestamp DESC LIMIT 5;"
```

### Option 4: Manual Collection Test

Test the collector manually to see detailed error messages:

```bash
docker exec -it dc_clarionchain_collector python -c "
from collector.bitview_collector import BitViewCollector
collector = BitViewCollector()
collector.collect()
"
```

## Expected Behavior

**When API is working:**
1. Collector fetches data from BitView API
2. Creates metric tables (e.g., `metric_market_cap`)
3. Stores data with z-scores
4. Dashboard automatically shows data

**When API is down:**
1. Collector logs error messages
2. No metric tables created
3. Dashboard shows "No data"
4. Exchange and mempool data still collected

## Monitoring

**Check collector logs:**
```bash
docker logs dc_clarionchain_collector --tail 50 -f
```

**Check what data exists:**
```bash
# All tables
docker exec dc_clarionchain_postgres psql -U postgres -d clarionchain -c "\dt"

# Exchange prices
docker exec dc_clarionchain_postgres psql -U postgres -d clarionchain -c "SELECT COUNT(*) FROM exchange_prices;"

# Mempool data
docker exec dc_clarionchain_postgres psql -U postgres -d clarionchain -c "SELECT COUNT(*) FROM mempool_data;"
```

## Next Steps

1. **Wait for API to recover** - Check periodically: `curl -I https://brk.openonchain.dev/api/vecs/ids`
2. **Monitor collector logs** - Watch for when API comes back online
3. **Verify other data sources** - Exchange and mempool should still be collecting
4. **Once API is back** - Data will start appearing in dashboard automatically
