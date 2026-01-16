"""
Price stream collector.
Collects real-time Bitcoin price data from multiple exchanges every 60 seconds.
Exposes metrics to Prometheus for Grafana visualization.
"""

import os
import requests
import psycopg2
from datetime import datetime
import time
from prometheus_client import Gauge, start_http_server
from threading import Thread

# Prometheus metrics
price_gauges = {
    'coinbase': Gauge('bitcoin_price_coinbase_usd', 'BTC price from Coinbase', ['exchange']),
    'kraken': Gauge('bitcoin_price_kraken_usd', 'BTC price from Kraken', ['exchange']),
    'bitstamp': Gauge('bitcoin_price_bitstamp_usd', 'BTC price from Bitstamp', ['exchange'])
}

volume_gauges = {
    'coinbase': Gauge('bitcoin_volume_24h_coinbase_usd', '24h volume from Coinbase', ['exchange']),
    'kraken': Gauge('bitcoin_volume_24h_kraken_usd', '24h volume from Kraken', ['exchange']),
    'bitstamp': Gauge('bitcoin_volume_24h_bitstamp_usd', '24h volume from Bitstamp', ['exchange'])
}

class PriceStream:
    def __init__(self, running_flag=None):
        self.db_url = os.getenv('DB_URL', 'postgresql://postgres:postgres@postgres:5432/clarionchain')
        self.conn = None
        self.running = running_flag if running_flag is not None else True
        self._running_flag = running_flag  # Keep reference to shared flag
        self.exchanges = {
            'coinbase': 'https://api.exchange.coinbase.com/products/BTC-USD/ticker',
            'kraken': 'https://api.kraken.com/0/public/Ticker?pair=XBTUSD',
            'bitstamp': 'https://www.bitstamp.net/api/v2/ticker/btcusd/'
        }
    
    def _get_connection(self):
        """Get or create database connection"""
        if self.conn is None or self.conn.closed:
            self.conn = psycopg2.connect(self.db_url)
        return self.conn
    
    def _fetch_coinbase(self):
        """Fetch price from Coinbase"""
        try:
            response = requests.get(self.exchanges['coinbase'], timeout=10)
            response.raise_for_status()
            data = response.json()
            return {
                'exchange': 'coinbase',
                'symbol': 'BTC-USD',
                'price': float(data['price']),
                'volume_24h': None  # Coinbase doesn't provide 24h volume in ticker
            }
        except Exception as e:
            print(f"Error fetching Coinbase: {e}", flush=True)
            return None
    
    def _fetch_kraken(self):
        """Fetch price from Kraken"""
        try:
            response = requests.get(self.exchanges['kraken'], timeout=10)
            response.raise_for_status()
            data = response.json()
            if 'result' in data and 'XXBTZUSD' in data['result']:
                ticker = data['result']['XXBTZUSD']
                return {
                    'exchange': 'kraken',
                    'symbol': 'XBTUSD',
                    'price': float(ticker['c'][0]),  # Last trade price
                    'volume_24h': float(ticker['v'][1])  # 24h volume
                }
        except Exception as e:
            print(f"Error fetching Kraken: {e}", flush=True)
            return None
    
    def _fetch_bitstamp(self):
        """Fetch price from Bitstamp"""
        try:
            response = requests.get(self.exchanges['bitstamp'], timeout=10)
            response.raise_for_status()
            data = response.json()
            return {
                'exchange': 'bitstamp',
                'symbol': 'BTCUSD',
                'price': float(data['last']),
                'volume_24h': float(data['volume']) * float(data['last'])  # Volume in USD
            }
        except Exception as e:
            print(f"Error fetching Bitstamp: {e}", flush=True)
            return None
    
    def _store_price_data(self, price_data):
        """Store price data in database"""
        if not price_data:
            return
        
        conn = self._get_connection()
        cur = conn.cursor()
        
        try:
            cur.execute("""
                INSERT INTO exchange_prices (exchange, symbol, price, volume_24h, timestamp)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (exchange, symbol, timestamp) DO UPDATE SET
                    price = EXCLUDED.price,
                    volume_24h = EXCLUDED.volume_24h
            """, (
                price_data['exchange'],
                price_data['symbol'],
                price_data['price'],
                price_data.get('volume_24h'),
                datetime.now()
            ))
            conn.commit()
        except Exception as e:
            conn.rollback()
            print(f"Error storing price data: {e}", flush=True)
        finally:
            cur.close()
    
    def _update_prometheus_metrics(self, price_data):
        """Update Prometheus metrics with price data"""
        if not price_data:
            return
        
        exchange = price_data['exchange']
        if exchange in price_gauges:
            price_gauges[exchange].labels(exchange=exchange).set(price_data['price'])
        
        if exchange in volume_gauges and price_data.get('volume_24h') is not None:
            volume_gauges[exchange].labels(exchange=exchange).set(price_data['volume_24h'])
    
    def _fetch_exchange(self, exchange_name):
        """Fetch price from a specific exchange"""
        try:
            if exchange_name == 'coinbase':
                return self._fetch_coinbase()
            elif exchange_name == 'kraken':
                return self._fetch_kraken()
            elif exchange_name == 'bitstamp':
                return self._fetch_bitstamp()
        except Exception as e:
            print(f"Error collecting from {exchange_name}: {e}", flush=True)
            return None
    
    def collect(self):
        """Main collection method - fetches from all exchanges"""
        print("Starting price stream collection...", flush=True)
        
        # Fetch from all exchanges
        for exchange_name in ['coinbase', 'kraken', 'bitstamp']:
            try:
                data = self._fetch_exchange(exchange_name)
                
                if data:
                    # Store in database
                    self._store_price_data(data)
                    # Update Prometheus metrics
                    self._update_prometheus_metrics(data)
                    print(f"✓ {exchange_name}: ${data['price']:.2f}", flush=True)
                
                time.sleep(0.5)  # Rate limiting between exchanges
            except Exception as e:
                print(f"Error collecting from {exchange_name}: {e}", flush=True)
                continue
        
        print("Price stream collection cycle complete", flush=True)
    
    def run(self):
        """Run price stream in a loop every 60 seconds"""
        while self._is_running():
            try:
                self.collect()
            except Exception as e:
                print(f"Error in price stream: {e}", flush=True)
            
            if not self._is_running():
                break
            
            # Sleep for 60 seconds
            sleep_time = 0
            while sleep_time < 60 and self._is_running():
                time.sleep(1)
                sleep_time += 1
    
    def _is_running(self):
        """Check if we should continue running"""
        if self._running_flag is not None:
            # If it's a list, check the first element (shared reference)
            if isinstance(self._running_flag, list):
                return self._running_flag[0]
            return self._running_flag
        return self.running
    
    def stop(self):
        """Stop the price stream"""
        self.running = False

def start_price_stream_server():
    """Start Prometheus metrics server and price stream"""
    # Start Prometheus HTTP server on port 8000
    start_http_server(8000)
    print("Prometheus metrics server started on port 8000", flush=True)
    
    # Create and run price stream
    price_stream = PriceStream()
    price_stream.run()

if __name__ == '__main__':
    start_price_stream_server()
