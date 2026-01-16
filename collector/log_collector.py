"""
Log collector - Captures Docker container logs and stores them in PostgreSQL
"""

import os
import re
import psycopg2
from datetime import datetime
from typing import Optional, Tuple

try:
    import docker
    DOCKER_AVAILABLE = True
except ImportError:
    DOCKER_AVAILABLE = False


class LogCollector:
    """Collects logs from Docker containers and stores them in PostgreSQL"""
    
    def __init__(self):
        self.db_url = os.getenv('DB_URL', 'postgresql://postgres:postgres@postgres:5432/clarionchain')
        self.container_name = 'dc_clarionchain_collector'
        self.docker_client = None
        self.last_timestamp = None
        
        if not DOCKER_AVAILABLE:
            print("Docker module not available, log collection disabled", flush=True)
            return
        
        try:
            self.docker_client = docker.from_env()
            print("Log collector initialized", flush=True)
        except Exception as e:
            print(f"Failed to connect to Docker: {e}", flush=True)
    
    def _get_connection(self):
        """Get PostgreSQL connection"""
        return psycopg2.connect(self.db_url)
    
    def _parse_log_line(self, line: str) -> Tuple[Optional[str], str]:
        """
        Parse a Docker log line to extract log level and message.
        Docker logs format: timestamp container_name log_level message
        """
        # Try to detect log level patterns
        log_level = None
        message = line.strip()
        
        # Common log level patterns
        level_patterns = {
            'ERROR': r'\b(ERROR|Error|error|FATAL|Fatal|fatal)\b',
            'WARN': r'\b(WARN|Warn|warn|WARNING|Warning|warning)\b',
            'INFO': r'\b(INFO|Info|info)\b',
            'DEBUG': r'\b(DEBUG|Debug|debug)\b'
        }
        
        for level, pattern in level_patterns.items():
            if re.search(pattern, message):
                log_level = level
                break
        
        # If no level found, default to INFO
        if log_level is None:
            log_level = 'INFO'
        
        return log_level, message
    
    def collect(self):
        """Collect recent logs from the collector container"""
        if not DOCKER_AVAILABLE or not self.docker_client:
            return
        
        try:
            container = self.docker_client.containers.get(self.container_name)
        except docker.errors.NotFound:
            print(f"Container {self.container_name} not found", flush=True)
            return
        except Exception as e:
            print(f"Error getting container: {e}", flush=True)
            return
        
        try:
            # Get logs (last 100 lines, no timestamps from Docker)
            logs = container.logs(tail=100, timestamps=False).decode('utf-8', errors='ignore')
            
            # Parse and store logs
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Get the most recent log timestamp to avoid duplicates
            cursor.execute("""
                SELECT MAX(timestamp) FROM container_logs 
                WHERE container_name = %s
            """, (self.container_name,))
            result = cursor.fetchone()
            last_db_timestamp = result[0] if result[0] else None
            
            lines_added = 0
            for line in logs.split('\n'):
                if not line.strip():
                    continue
                
                log_level, log_message = self._parse_log_line(line)
                
                # Insert log entry
                try:
                    cursor.execute("""
                        INSERT INTO container_logs (container_name, log_level, log_message, timestamp)
                        VALUES (%s, %s, %s, NOW())
                        ON CONFLICT DO NOTHING
                    """, (self.container_name, log_level, log_message))
                    lines_added += 1
                except Exception as e:
                    # Skip duplicate or invalid entries
                    continue
            
            conn.commit()
            cursor.close()
            conn.close()
            
            # Keep only last 1000 log entries per container
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                DELETE FROM container_logs
                WHERE id NOT IN (
                    SELECT id FROM container_logs
                    WHERE container_name = %s
                    ORDER BY timestamp DESC
                    LIMIT 1000
                ) AND container_name = %s
            """, (self.container_name, self.container_name))
            conn.commit()
            cursor.close()
            conn.close()
            
        except Exception as e:
            print(f"Error collecting logs: {e}", flush=True)
    
    def run(self, running_flag):
        """Run log collection in a loop"""
        while running_flag[0]:
            try:
                self.collect()
            except Exception as e:
                print(f"Error in log collector: {e}", flush=True)
            
            # Collect logs every 30 seconds
            import time
            sleep_time = 0
            while sleep_time < 30 and running_flag[0]:
                time.sleep(1)
                sleep_time += 1
