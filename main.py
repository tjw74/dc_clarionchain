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
from collector.strategy_collector import StrategyCollector

# Mempool collector disabled - will be re-enabled later with proper data management
MEMPOOL_COLLECTOR_ENABLED = False

# Status collector requires docker module - import lazily
STATUS_COLLECTOR_AVAILABLE = False
try:
    import docker
    from collector.status_collector import StatusCollector
    from collector.log_collector import LogCollector
    STATUS_COLLECTOR_AVAILABLE = True
except ImportError:
    print("Status collector not available (docker module missing), skipping...", flush=True)
    LogCollector = None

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
        strategy_collector = StrategyCollector()
        
        self.collectors = [
            bitview_collector,
            price_stream,
            strategy_collector
        ]
        
        # Mempool collector disabled - will be re-enabled later with proper data management
        if MEMPOOL_COLLECTOR_ENABLED:
            mempool_collector = MempoolCollector()
            self.collectors.append(mempool_collector)
            print("Mempool collector enabled", flush=True)
        else:
            print("Mempool collector disabled (will be re-enabled later with proper data management)", flush=True)
        
        # Add status collector if available
        if STATUS_COLLECTOR_AVAILABLE:
            status_collector = StatusCollector()
            self.collectors.append(status_collector)
            print("Starting container status collection...", flush=True)
            
            # Add log collector
            log_collector = LogCollector()
            self.collectors.append(log_collector)
            print("Starting log collection...", flush=True)
        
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
        elif STATUS_COLLECTOR_AVAILABLE and isinstance(collector, StatusCollector):
            # Status collector runs every 30 seconds
            while self.running[0]:
                try:
                    collector.collect()
                except Exception as e:
                    print(f"Error in {collector.__class__.__name__}: {e}", flush=True)
                
                if not self.running[0]:
                    break
                
                # Sleep for 30 seconds
                sleep_time = 0
                while sleep_time < 30 and self.running[0]:
                    time.sleep(1)
                    sleep_time += 1
        elif STATUS_COLLECTOR_AVAILABLE and isinstance(collector, LogCollector):
            # Log collector runs in its own loop
            collector.run(self.running)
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
