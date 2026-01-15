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
from collector.bitview_collector import BitViewCollector
from collector.exchange_collector import ExchangeCollector
from collector.mempool_collector import MempoolCollector

class CollectorService:
    def __init__(self):
        self.running = True
        self.collectors = []
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        print(f"Received signal {signum}, shutting down...")
        self.running = False
    
    def start(self):
        """Start all collector services"""
        print("Starting data collection service...")
        
        # Initialize collectors
        bitview_collector = BitViewCollector()
        exchange_collector = ExchangeCollector()
        mempool_collector = MempoolCollector()
        
        self.collectors = [
            bitview_collector,
            exchange_collector,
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
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            self.running = False
        
        print("Shutting down collectors...")
        # Collectors will stop on next iteration when self.running is False
    
    def _run_collector(self, collector):
        """Run a collector in a loop"""
        while self.running:
            try:
                collector.collect()
            except Exception as e:
                print(f"Error in {collector.__class__.__name__}: {e}", flush=True)
            
            if not self.running:
                break
            
            # Sleep for collection interval
            interval = int(os.getenv('COLLECTION_INTERVAL', '3600'))
            sleep_time = 0
            while sleep_time < interval and self.running:
                time.sleep(1)
                sleep_time += 1

if __name__ == '__main__':
    service = CollectorService()
    service.start()
