"""
Mempool.space data collector.
Collects real-time block confirmation and mempool data.
"""

import os
import requests
import psycopg2
from psycopg2.extras import Json
from datetime import datetime
import time

class MempoolCollector:
    def __init__(self):
        self.db_url = os.getenv('DB_URL', 'postgresql://postgres:postgres@postgres:5432/clarionchain')
        self.api_url = 'https://mempool.space/api'
        self.conn = None
    
    def _get_connection(self):
        """Get or create database connection"""
        if self.conn is None or self.conn.closed:
            self.conn = psycopg2.connect(self.db_url)
        return self.conn
    
    def _fetch_block_tip(self):
        """Fetch current block tip"""
        try:
            response = requests.get(f"{self.api_url}/blocks/tip/height", timeout=10)
            response.raise_for_status()
            return int(response.text)
        except Exception as e:
            print(f"Error fetching block tip: {e}")
            return None
    
    def _fetch_mempool_stats(self):
        """Fetch mempool statistics"""
        try:
            response = requests.get(f"{self.api_url}/mempool", timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error fetching mempool stats: {e}")
            return None
    
    def _fetch_fees(self):
        """Fetch recommended fees"""
        try:
            response = requests.get(f"{self.api_url}/v1/fees/recommended", timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error fetching fees: {e}")
            return None
    
    def _fetch_difficulty_adjustment(self):
        """Fetch difficulty adjustment estimate"""
        try:
            response = requests.get(f"{self.api_url}/v1/difficulty-adjustment", timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error fetching difficulty adjustment: {e}")
            return None
    
    def _store_mempool_data(self, metric_type, data):
        """Store mempool data in database"""
        if not data:
            return
        
        conn = self._get_connection()
        cur = conn.cursor()
        
        try:
            cur.execute("""
                INSERT INTO mempool_data (metric_type, value, timestamp)
                VALUES (%s, %s, %s)
            """, (metric_type, Json(data), datetime.now()))
            conn.commit()
        except Exception as e:
            conn.rollback()
            print(f"Error storing mempool data ({metric_type}): {e}")
        finally:
            cur.close()
    
    def collect(self):
        """Main collection method"""
        print("Starting mempool.space data collection...")
        
        # Collect block tip
        block_tip = self._fetch_block_tip()
        if block_tip:
            self._store_mempool_data('block_tip', {'height': block_tip})
        
        time.sleep(0.5)
        
        # Collect mempool stats
        mempool_stats = self._fetch_mempool_stats()
        if mempool_stats:
            self._store_mempool_data('mempool_stats', mempool_stats)
        
        time.sleep(0.5)
        
        # Collect fees
        fees = self._fetch_fees()
        if fees:
            self._store_mempool_data('fees', fees)
        
        time.sleep(0.5)
        
        # Collect difficulty adjustment
        difficulty = self._fetch_difficulty_adjustment()
        if difficulty:
            self._store_mempool_data('difficulty_adjustment', difficulty)
        
        print("Mempool collection cycle complete")
