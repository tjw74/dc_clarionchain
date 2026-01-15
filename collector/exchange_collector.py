"""
Exchange price data collector.
Collects real-time price data from cryptocurrency exchanges.
"""

import os
import requests
import psycopg2
from datetime import datetime
import time

class ExchangeCollector:
    def __init__(self):
        self.db_url = os.getenv('DB_URL', 'postgresql://postgres:postgres@postgres:5432/clarionchain')
        self.conn = None
        self.exchanges = {
            'binance': 'https://api.binance.com/api/v3/ticker/24hr?symbol=BTCUSDT',
            'coinbase': 'https://api.exchange.coinbase.com/products/BTC-USD/ticker',
            'kraken': 'https://api.kraken.com/0/public/Ticker?pair=XBTUSD'
        }
    
    def _get_connection(self):
        """Get or create database connection"""
        if self.conn is None or self.conn.closed:
            self.conn = psycopg2.connect(self.db_url)
        return self.conn
    
    def _fetch_binance(self):
        """Fetch price from Binance"""
        try:
            response = requests.get(self.exchanges['binance'], timeout=10)
            response.raise_for_status()
            data = response.json()
            return {
                'exchange': 'binance',
                'symbol': 'BTCUSDT',
                'price': float(data['lastPrice']),
                'volume_24h': float(data['quoteVolume'])
            }
        except Exception as e:
            print(f"Error fetching Binance: {e}")
            return None
    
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
            print(f"Error fetching Coinbase: {e}")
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
            print(f"Error fetching Kraken: {e}")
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
            print(f"Error storing price data: {e}")
        finally:
            cur.close()
    
    def collect(self):
        """Main collection method"""
        print("Starting exchange price collection...")
        
        # Fetch from all exchanges
        for exchange_name in ['binance', 'coinbase', 'kraken']:
            try:
                if exchange_name == 'binance':
                    data = self._fetch_binance()
                elif exchange_name == 'coinbase':
                    data = self._fetch_coinbase()
                elif exchange_name == 'kraken':
                    data = self._fetch_kraken()
                
                if data:
                    self._store_price_data(data)
                
                time.sleep(0.5)  # Rate limiting
            except Exception as e:
                print(f"Error collecting from {exchange_name}: {e}")
                continue
        
        print("Exchange collection cycle complete")
