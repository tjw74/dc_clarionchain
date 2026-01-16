#!/usr/bin/env python3
"""
Main entry point for the data collector service.
Coordinates collection from BitView API, exchanges, and mempool.space
"""

import os
import time
import signal
import sys
from threading import Thread
from prometheus_client import start_http_server
from collector.bitview_collector import BitViewCollector
from collector.price_stream import PriceStream
from collector.mempool_collector import MempoolCollector

class CollectorService:
    def __init__(self):
        self.running = [True]  # Use list for shared reference
        self.collectors = []
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        print(f"Received signal {signum}, shutting down...", flush=True)
        self.running[0] = False
        # Stop all collectors
        for collector in self.collectors:
            if hasattr(collector, 'stop'):
                collector.stop()
    
    def start(self):
        """Start all collector services"""
        print("Starting data collection service...")
        
        # Start Prometheus metrics server on port 8000
        start_http_server(8000)
        print("Prometheus metrics server started on port 8000", flush=True)
        
        # Initialize collectors
        bitview_collector = BitViewCollector()
        # Pass running flag reference to price_stream for proper synchronization
        price_stream = PriceStream(running_flag=self.running)
        mempool_collector = MempoolCollector()
        
        self.collectors = [
            bitview_collector,
            price_stream,
            mempool_collector
        ]
        
        # Start collectors in separate threads
        threads = []
        for collector in self.collectors:
            thread = Thread(target=self._run_collector, args=(collector,), daemon=True)
            thread.start()
            threads.append(thread)
        
        print("All collectors started. Waiting for shutdown signal...")
        
        # Wait for shutdown signal
        try:
            while self.running[0]:
                time.sleep(1)
        except KeyboardInterrupt:
            self.running[0] = False
        
        print("Shutting down collectors...")
        # Collectors will stop on next iteration when self.running is False
    
    def _run_collector(self, collector):
        """Run a collector in a loop"""
        # Price stream runs its own loop with 60-second intervals
        if isinstance(collector, PriceStream):
            collector.run()
        else:
            # Other collectors use the collection interval
            while self.running[0]:
                try:
                    collector.collect()
                except Exception as e:
                    print(f"Error in {collector.__class__.__name__}: {e}", flush=True)
                
                if not self.running[0]:
                    break
                
                # Sleep for collection interval
                interval = int(os.getenv('COLLECTION_INTERVAL', '3600'))
                sleep_time = 0
                while sleep_time < interval and self.running[0]:
                    time.sleep(1)
                    sleep_time += 1

if __name__ == '__main__':
    service = CollectorService()
    service.start()
