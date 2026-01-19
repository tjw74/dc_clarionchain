"""
BitView API data collector.
Collects Bitcoin on-chain metrics from BitView API.
"""

import os
import requests
import psycopg2
from psycopg2.extras import execute_values
import numpy as np
from datetime import datetime, timedelta
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

class BitViewCollector:
    def __init__(self):
        self.api_url = os.getenv('BITVIEW_API_URL', 'https://bitview.space')
        self.db_url = os.getenv('DB_URL', 'postgresql://postgres:postgres@postgres:5432/clarionchain')
        self.essential_metrics = [
            'price_close', 'price_open', 'price_high', 'price_low', 
            'market_cap', 'realized_cap', 'supply', 'hash_rate', 
            'difficulty', 'block_count', 'fee_sum',
            'realized_price', 'true_market_mean', 'vaulted_price',
            'realized_profit', 'realized_loss', 'unrealized_profit', 'unrealized_loss'
        ]
        self.time_windows = {
            '30d': 30,
            '90d': 90,
            '155d': 155,
            '180d': 180,
            '1y': 365,
            '2y': 730,
            '3y': 1095,
            '4y': 1460,
            '8y': 2920,
            'full': None
        }
    
    def _get_connection(self):
        """Get or create database connection (thread-safe)"""
        # Each thread should have its own connection
        # Use thread-local storage or create new connection per thread
        return psycopg2.connect(self.db_url)
    
    def _discover_metrics(self):
        """Discover available metrics from BitView API"""
        try:
            response = requests.get(f"{self.api_url}/api/vecs/ids", timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error discovering metrics: {e}", flush=True)
            return []
    
    def _fetch_metric_data(self, metric_name, days=10000):
        """Fetch metric data from BitView API using /api/vecs/date-to-{metric} endpoint (parallel requests)"""
        try:
            params = {'from': f'-{days}'}
            
            # Fetch values and dates in parallel
            def fetch_values():
                url = f"{self.api_url}/api/vecs/date-to-{metric_name}"
                response = requests.get(url, params=params, timeout=60)
                response.raise_for_status()
                return response.json()
            
            def fetch_dates():
                date_url = f"{self.api_url}/api/vecs/date-to-date"
                date_response = requests.get(date_url, params=params, timeout=60)
                date_response.raise_for_status()
                return date_response.json()
            
            # Execute both requests in parallel
            with ThreadPoolExecutor(max_workers=2) as executor:
                values_future = executor.submit(fetch_values)
                dates_future = executor.submit(fetch_dates)
                
                values = values_future.result()
                dates = dates_future.result()
            
            # Combine dates and values
            data = []
            for i, value in enumerate(values):
                if i < len(dates) and value is not None:
                    try:
                        # Dates come as ISO strings
                        date_str = dates[i]
                        if isinstance(date_str, str):
                            date_obj = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
                        else:
                            # If date is already a datetime object or number, handle accordingly
                            continue
                        data.append({
                            'date': date_obj.date(),
                            'value': float(value)
                        })
                    except (ValueError, TypeError) as e:
                        continue
            
            return data
        except Exception as e:
            print(f"Error fetching {metric_name}: {e}", flush=True)
            return []
    
    def _calculate_z_scores(self, values, dates, current_index):
        """Calculate z-scores for all time windows at a specific point in time"""
        if not values or len(values) < 2 or current_index < 0:
            return {}
        
        z_scores = {}
        # Use data up to and including current_index
        historical_values = np.array(values[:current_index+1])
        historical_dates = np.array(dates[:current_index+1])
        current_value = values[current_index]
        current_date = dates[current_index]
        
        for window_name, days in self.time_windows.items():
            if days is None:
                # Full history up to current point
                window_values = historical_values
            else:
                # Get values within the window ending at current_date
                cutoff_date = current_date - timedelta(days=days)
                mask = historical_dates >= cutoff_date
                window_values = historical_values[mask]
            
            if len(window_values) < 2:
                continue
            
            mean = np.mean(window_values)
            std = np.std(window_values)
            
            if std == 0:
                z_scores[window_name] = 0.0
            else:
                z_scores[window_name] = (current_value - mean) / std
        
        return z_scores
    
    def _ensure_table_exists(self, metric_name):
        """Ensure table exists for metric"""
        conn = self._get_connection()
        cur = conn.cursor()
        
        table_name = f"metric_{metric_name.replace('-', '_')}"
        cur.execute("SELECT create_metric_table(%s)", (table_name,))
        conn.commit()
        cur.close()
        
        return table_name
    
    def _get_last_date(self, table_name):
        """Get the last collected date for a metric"""
        conn = self._get_connection()
        cur = conn.cursor()
        
        try:
            cur.execute(f"SELECT MAX(date) FROM {table_name}")
            result = cur.fetchone()
            return result[0] if result[0] else None
        except Exception:
            return None
        finally:
            cur.close()
    
    def _store_metric_data(self, metric_name, data):
        """Store metric data in database"""
        if not data:
            return
        
        table_name = self._ensure_table_exists(metric_name)
        conn = self._get_connection()
        cur = conn.cursor()
        
        # Get existing dates to avoid duplicates
        last_date = self._get_last_date(table_name)
        
        # Filter out data we already have
        if last_date:
            data = [d for d in data if d['date'] > last_date]
        
        if not data:
            cur.close()
            return
        
        # Prepare data for batch insert
        dates = [d['date'] for d in data]
        values = [d['value'] for d in data]
        
        # Calculate z-scores for each data point
        rows = []
        for i in range(len(data)):
            # Calculate z-scores using all historical data up to this point
            z_scores = self._calculate_z_scores(values, dates, i)
            
            row = (
                data[i]['date'],
                data[i]['value'],
                z_scores.get('30d'),
                z_scores.get('90d'),
                z_scores.get('155d'),
                z_scores.get('180d'),
                z_scores.get('1y'),
                z_scores.get('2y'),
                z_scores.get('3y'),
                z_scores.get('4y'),
                z_scores.get('8y'),
                z_scores.get('full')
            )
            rows.append(row)
        
        # Batch insert
        try:
            execute_values(
                cur,
                f"""
                INSERT INTO {table_name} 
                (date, value, z_score_30d, z_score_90d, z_score_155d, z_score_180d,
                 z_score_1y, z_score_2y, z_score_3y, z_score_4y, z_score_8y, z_score_full)
                VALUES %s
                ON CONFLICT (date) DO UPDATE SET
                    value = EXCLUDED.value,
                    z_score_30d = EXCLUDED.z_score_30d,
                    z_score_90d = EXCLUDED.z_score_90d,
                    z_score_155d = EXCLUDED.z_score_155d,
                    z_score_180d = EXCLUDED.z_score_180d,
                    z_score_1y = EXCLUDED.z_score_1y,
                    z_score_2y = EXCLUDED.z_score_2y,
                    z_score_3y = EXCLUDED.z_score_3y,
                    z_score_4y = EXCLUDED.z_score_4y,
                    z_score_8y = EXCLUDED.z_score_8y,
                    z_score_full = EXCLUDED.z_score_full
                """,
                rows
            )
            conn.commit()
            
            # Update metadata
            cur.execute("""
                INSERT INTO collection_metadata (metric_name, last_collected, total_records)
                VALUES (%s, %s, (SELECT COUNT(*) FROM {table_name}))
                ON CONFLICT (metric_name) DO UPDATE SET
                    last_collected = EXCLUDED.last_collected,
                    total_records = (SELECT COUNT(*) FROM {table_name}),
                    updated_at = CURRENT_TIMESTAMP
            """.format(table_name=table_name), (metric_name, datetime.now()))
            conn.commit()
            
            print(f"Stored {len(rows)} records for {metric_name}")
        except Exception as e:
            conn.rollback()
            print(f"Error storing {metric_name}: {e}")
        finally:
            cur.close()
    
    def _collect_single_metric(self, metric):
        """Collect a single metric (used for parallel execution)"""
        try:
            print(f"Collecting {metric}...", flush=True)
            data = self._fetch_metric_data(metric, days=10000)
            if data:
                self._store_metric_data(metric, data)
                print(f"✓ Collected {len(data)} records for {metric}", flush=True)
                return (metric, True, len(data))
            else:
                print(f"⚠️  No data returned for {metric}", flush=True)
                return (metric, False, 0)
        except Exception as e:
            print(f"Error collecting {metric}: {e}", flush=True)
            return (metric, False, 0)
    
    def collect(self):
        """Main collection method (parallel execution)"""
        print("Starting BitView data collection...", flush=True)
        
        # Check API availability first
        try:
            test_response = requests.get(f"{self.api_url}/api/vecs/ids", timeout=10)
            if test_response.status_code != 200:
                print(f"⚠️  BitView API returned status {test_response.status_code}. API may be down.", flush=True)
                print(f"   URL: {self.api_url}", flush=True)
                return
        except Exception as e:
            print(f"⚠️  Cannot connect to BitView API: {e}", flush=True)
            print(f"   URL: {self.api_url}", flush=True)
            print("   The API may be temporarily unavailable. Will retry on next cycle.", flush=True)
            return
        
        # Collect all metrics in parallel
        collected_count = 0
        max_workers = min(len(self.essential_metrics), 10)  # Limit concurrent requests to avoid overwhelming the API
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all metric collection tasks
            future_to_metric = {
                executor.submit(self._collect_single_metric, metric): metric 
                for metric in self.essential_metrics
            }
            
            # Process completed tasks as they finish
            for future in as_completed(future_to_metric):
                metric = future_to_metric[future]
                try:
                    result = future.result()
                    if result[1]:  # Success flag
                        collected_count += 1
                except Exception as e:
                    print(f"Unexpected error collecting {metric}: {e}", flush=True)
        
        print(f"BitView collection cycle complete. Collected {collected_count}/{len(self.essential_metrics)} metrics.", flush=True)
