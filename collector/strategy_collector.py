"""
Strategy stock price data collector.
Collects daily OHLC price data for MSTR and preferred stocks from Yahoo Finance.
"""

import os
import requests
import psycopg2
from psycopg2.extras import execute_values
from datetime import datetime, date
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

class StrategyCollector:
    def __init__(self):
        self.db_url = os.getenv('DB_URL', 'postgresql://postgres:postgres@postgres:5432/clarionchain')
        self.yahoo_base_url = "https://query1.finance.yahoo.com/v8/finance/chart"
        
        # Assets to collect: MSTR (from 2020-01-01), preferreds (full history)
        self.assets = {
            'MSTR': {'start_date': '2020-01-01', 'name': 'MicroStrategy Common Stock'},
            'STRK': {'start_date': None, 'name': 'Strike Preferred Stock'},
            'STRF': {'start_date': None, 'name': 'Strife Preferred Stock'},
            'STRC': {'start_date': None, 'name': 'Stretch Preferred Stock'},
            'STRD': {'start_date': None, 'name': 'Stride Preferred Stock'},
            'STRM': {'start_date': None, 'name': 'Stream Preferred Stock (EU)'}
        }
    
    def _get_connection(self):
        """Get or create database connection (thread-safe)"""
        return psycopg2.connect(self.db_url)
    
    def _ensure_table_exists(self):
        """Ensure strategy_stock_prices table exists"""
        conn = self._get_connection()
        cur = conn.cursor()
        
        try:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS strategy_stock_prices (
                    id SERIAL PRIMARY KEY,
                    symbol VARCHAR(10) NOT NULL,
                    date DATE NOT NULL,
                    open DOUBLE PRECISION,
                    high DOUBLE PRECISION,
                    low DOUBLE PRECISION,
                    close DOUBLE PRECISION,
                    volume BIGINT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(symbol, date)
                );
            """)
            
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_strategy_stock_prices_symbol 
                ON strategy_stock_prices(symbol);
            """)
            
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_strategy_stock_prices_date 
                ON strategy_stock_prices(date);
            """)
            
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_strategy_stock_prices_symbol_date 
                ON strategy_stock_prices(symbol, date);
            """)
            
            conn.commit()
        except Exception as e:
            conn.rollback()
            print(f"Error ensuring table exists: {e}", flush=True)
        finally:
            cur.close()
    
    def _get_last_date(self, symbol):
        """Get the last collected date for a symbol"""
        conn = self._get_connection()
        cur = conn.cursor()
        
        try:
            cur.execute("""
                SELECT MAX(date) FROM strategy_stock_prices WHERE symbol = %s
            """, (symbol,))
            result = cur.fetchone()
            return result[0] if result[0] else None
        except Exception:
            return None
        finally:
            cur.close()
    
    def _fetch_yahoo_data(self, symbol, start_timestamp):
        """Fetch historical price data from Yahoo Finance API"""
        try:
            url = f"{self.yahoo_base_url}/{symbol}"
            params = {
                'period1': start_timestamp,
                'period2': 9999999999,  # Far future to get all available data
                'interval': '1d'
            }
            headers = {
                'User-Agent': 'Mozilla/5.0'
            }
            
            response = requests.get(url, params=params, headers=headers, timeout=60)
            response.raise_for_status()
            data = response.json()
            
            # Parse Yahoo Finance response
            if 'chart' not in data or 'result' not in data['chart']:
                print(f"No data returned for {symbol}", flush=True)
                return []
            
            result = data['chart']['result'][0]
            
            if 'timestamp' not in result or 'indicators' not in result:
                print(f"Invalid data structure for {symbol}", flush=True)
                return []
            
            timestamps = result['timestamp']
            quote = result['indicators']['quote'][0]
            
            # Extract OHLC data
            opens = quote.get('open', [])
            highs = quote.get('high', [])
            lows = quote.get('low', [])
            closes = quote.get('close', [])
            volumes = quote.get('volume', [])
            
            # Combine data
            price_data = []
            for i, timestamp in enumerate(timestamps):
                if i < len(closes) and closes[i] is not None:
                    try:
                        # Convert timestamp to date
                        price_date = date.fromtimestamp(timestamp)
                        
                        price_data.append({
                            'date': price_date,
                            'open': opens[i] if i < len(opens) and opens[i] is not None else None,
                            'high': highs[i] if i < len(highs) and highs[i] is not None else None,
                            'low': lows[i] if i < len(lows) and lows[i] is not None else None,
                            'close': closes[i],
                            'volume': int(volumes[i]) if i < len(volumes) and volumes[i] is not None else None
                        })
                    except (ValueError, TypeError, IndexError) as e:
                        continue
            
            return price_data
        except Exception as e:
            print(f"Error fetching {symbol} from Yahoo Finance: {e}", flush=True)
            return []
    
    def _store_price_data(self, symbol, price_data):
        """Store price data in database"""
        if not price_data:
            return
        
        conn = self._get_connection()
        cur = conn.cursor()
        
        # Get existing dates to avoid duplicates
        last_date = self._get_last_date(symbol)
        
        # Filter out data we already have
        if last_date:
            price_data = [d for d in price_data if d['date'] > last_date]
        
        if not price_data:
            cur.close()
            return
        
        # Prepare data for batch insert
        rows = [
            (
                symbol,
                d['date'],
                d['open'],
                d['high'],
                d['low'],
                d['close'],
                d['volume']
            )
            for d in price_data
        ]
        
        # Batch insert
        try:
            execute_values(
                cur,
                """
                INSERT INTO strategy_stock_prices 
                (symbol, date, open, high, low, close, volume)
                VALUES %s
                ON CONFLICT (symbol, date) DO UPDATE SET
                    open = EXCLUDED.open,
                    high = EXCLUDED.high,
                    low = EXCLUDED.low,
                    close = EXCLUDED.close,
                    volume = EXCLUDED.volume
                """,
                rows
            )
            conn.commit()
            
            # Update metadata
            cur.execute("""
                INSERT INTO collection_metadata (metric_name, last_collected, total_records)
                VALUES (%s, %s, (SELECT COUNT(*) FROM strategy_stock_prices WHERE symbol = %s))
                ON CONFLICT (metric_name) DO UPDATE SET
                    last_collected = EXCLUDED.last_collected,
                    total_records = (SELECT COUNT(*) FROM strategy_stock_prices WHERE symbol = %s),
                    updated_at = CURRENT_TIMESTAMP
            """, (f"strategy_{symbol}", datetime.now(), symbol, symbol))
            conn.commit()
            
            print(f"Stored {len(rows)} records for {symbol}", flush=True)
        except Exception as e:
            conn.rollback()
            print(f"Error storing {symbol}: {e}", flush=True)
        finally:
            cur.close()
    
    def _collect_single_asset(self, symbol, asset_info):
        """Collect a single asset (used for parallel execution)"""
        try:
            print(f"Collecting {symbol} ({asset_info['name']})...", flush=True)
            
            # Determine start timestamp
            if asset_info['start_date']:
                # MSTR: start from 2020-01-01
                start_timestamp = int(datetime.strptime(asset_info['start_date'], '%Y-%m-%d').timestamp())
            else:
                # Preferreds: get full history (start from 2020-01-01 as minimum)
                start_timestamp = int(datetime.strptime('2020-01-01', '%Y-%m-%d').timestamp())
            
            price_data = self._fetch_yahoo_data(symbol, start_timestamp)
            if price_data:
                self._store_price_data(symbol, price_data)
                print(f"✓ Collected {len(price_data)} records for {symbol}", flush=True)
                return (symbol, True, len(price_data))
            else:
                print(f"⚠️  No data returned for {symbol}", flush=True)
                return (symbol, False, 0)
        except Exception as e:
            print(f"Error collecting {symbol}: {e}", flush=True)
            return (symbol, False, 0)
    
    def collect(self):
        """Main collection method (parallel execution)"""
        print("Starting Strategy stock price collection...", flush=True)
        
        # Ensure table exists
        self._ensure_table_exists()
        
        # Collect all assets in parallel
        collected_count = 0
        max_workers = min(len(self.assets), 6)  # Limit concurrent requests
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all asset collection tasks
            future_to_symbol = {
                executor.submit(self._collect_single_asset, symbol, asset_info): symbol 
                for symbol, asset_info in self.assets.items()
            }
            
            # Process completed tasks as they finish
            for future in as_completed(future_to_symbol):
                symbol = future_to_symbol[future]
                try:
                    result = future.result()
                    if result[1]:  # Success flag
                        collected_count += 1
                except Exception as e:
                    print(f"Unexpected error collecting {symbol}: {e}", flush=True)
        
        print(f"Strategy collection cycle complete. Collected {collected_count}/{len(self.assets)} assets.", flush=True)
