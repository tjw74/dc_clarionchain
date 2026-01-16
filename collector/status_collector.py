"""
Container status collector.
Collects Docker container metadata and stores in PostgreSQL.
"""

import os
import psycopg2
from datetime import datetime, timedelta
import time

try:
    import docker
    DOCKER_AVAILABLE = True
except ImportError:
    DOCKER_AVAILABLE = False

class StatusCollector:
    def __init__(self):
        self.db_url = os.getenv('DB_URL', 'postgresql://postgres:postgres@postgres:5432/clarionchain')
        self.conn = None
        if not DOCKER_AVAILABLE:
            print("Docker module not available, status collector disabled", flush=True)
            self.docker_client = None
        else:
            try:
                self.docker_client = docker.from_env()
            except Exception as e:
                print(f"Error connecting to Docker: {e}", flush=True)
                self.docker_client = None
    
    def _get_connection(self):
        """Get or create database connection"""
        if self.conn is None or self.conn.closed:
            self.conn = psycopg2.connect(self.db_url)
        return self.conn
    
    def _calculate_uptime(self, created_at, started_at):
        """Calculate uptime in seconds"""
        if not started_at:
            return None
        try:
            if isinstance(started_at, str):
                # Handle ISO format strings
                if 'T' in started_at:
                    started_at = datetime.fromisoformat(started_at.replace('Z', '+00:00'))
                else:
                    # Handle Unix timestamp as string
                    started_at = datetime.fromtimestamp(float(started_at))
            elif isinstance(started_at, (int, float)):
                # Handle Unix timestamp
                started_at = datetime.fromtimestamp(started_at)
            
            # Uptime is time since started_at
            if started_at:
                now = datetime.now(started_at.tzinfo) if hasattr(started_at, 'tzinfo') and started_at.tzinfo else datetime.now()
                uptime = (now - started_at).total_seconds()
                return max(0, int(uptime))
        except Exception as e:
            print(f"Error calculating uptime: {e}", flush=True)
        return None
    
    def _extract_service_name(self, container_name):
        """Extract service name from container name"""
        # Remove 'dc_clarionchain_' prefix if present
        if container_name.startswith('dc_clarionchain_'):
            return container_name.replace('dc_clarionchain_', '')
        return container_name
    
    def collect(self):
        """Collect container status from Docker"""
        if not self.docker_client:
            print("Docker client not available, skipping status collection", flush=True)
            return
        
        print("Collecting container status...", flush=True)
        
        try:
            containers = self.docker_client.containers.list(all=True)
            clarionchain_containers = [
                c for c in containers 
                if c.name.startswith('dc_clarionchain_') or 'clarionchain' in c.name.lower()
            ]
            
            conn = self._get_connection()
            cur = conn.cursor()
            
            for container in clarionchain_containers:
                try:
                    container.reload()
                    attrs = container.attrs
                    
                    # Extract information
                    container_name = container.name
                    service_name = self._extract_service_name(container_name)
                    status = container.status
                    
                    # Health status
                    health_status = None
                    if 'Health' in attrs.get('State', {}):
                        health_status = attrs['State']['Health'].get('Status', 'unknown')
                    
                    # Image information
                    image_name = attrs.get('Config', {}).get('Image', '').split(':')[0] if ':' in attrs.get('Config', {}).get('Image', '') else attrs.get('Config', {}).get('Image', '')
                    image_tag = attrs.get('Config', {}).get('Image', '').split(':')[-1] if ':' in attrs.get('Config', {}).get('Image', '') else 'latest'
                    image_id = attrs.get('Image', '').split(':')[-1][:12] if ':' in attrs.get('Image', '') else attrs.get('Image', '')[:12]
                    
                    # Timestamps
                    created_at = None
                    if attrs.get('Created'):
                        try:
                            if isinstance(attrs['Created'], (int, float)):
                                created_at = datetime.fromtimestamp(attrs['Created'])
                            elif isinstance(attrs['Created'], str):
                                if 'T' in attrs['Created']:
                                    created_at = datetime.fromisoformat(attrs['Created'].replace('Z', '+00:00'))
                                else:
                                    created_at = datetime.fromtimestamp(float(attrs['Created']))
                        except Exception as e:
                            print(f"Error parsing created_at: {e}", flush=True)
                    
                    started_at = None
                    if attrs.get('State', {}).get('StartedAt'):
                        try:
                            started_str = attrs['State']['StartedAt']
                            if isinstance(started_str, str):
                                if 'T' in started_str:
                                    started_at = datetime.fromisoformat(started_str.replace('Z', '+00:00'))
                                else:
                                    started_at = datetime.fromtimestamp(float(started_str))
                            elif isinstance(started_str, (int, float)):
                                started_at = datetime.fromtimestamp(started_str)
                        except Exception as e:
                            print(f"Error parsing started_at: {e}", flush=True)
                    
                    # Uptime
                    uptime_seconds = self._calculate_uptime(created_at, started_at)
                    
                    # Restart count
                    restart_count = attrs.get('RestartCount', 0)
                    
                    # Port mappings
                    ports = attrs.get('NetworkSettings', {}).get('Ports', {})
                    port_mappings = []
                    for container_port, host_ports in ports.items():
                        if host_ports:
                            for host_port in host_ports:
                                port_mappings.append(f"{host_port.get('HostIp', '0.0.0.0')}:{host_port.get('HostPort', '')}->{container_port}")
                    port_mappings_str = ', '.join(port_mappings) if port_mappings else None
                    
                    # Insert or update
                    cur.execute("""
                        INSERT INTO container_metadata 
                        (container_name, service_name, status, health_status, image_name, image_tag, 
                         image_id, created_at, started_at, uptime_seconds, restart_count, port_mappings, last_updated)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
                        ON CONFLICT (container_name) DO UPDATE SET
                            service_name = EXCLUDED.service_name,
                            status = EXCLUDED.status,
                            health_status = EXCLUDED.health_status,
                            image_name = EXCLUDED.image_name,
                            image_tag = EXCLUDED.image_tag,
                            image_id = EXCLUDED.image_id,
                            created_at = EXCLUDED.created_at,
                            started_at = EXCLUDED.started_at,
                            uptime_seconds = EXCLUDED.uptime_seconds,
                            restart_count = EXCLUDED.restart_count,
                            port_mappings = EXCLUDED.port_mappings,
                            last_updated = CURRENT_TIMESTAMP
                    """, (
                        container_name,
                        service_name,
                        status,
                        health_status,
                        image_name,
                        image_tag,
                        image_id,
                        created_at,
                        started_at,
                        uptime_seconds,
                        restart_count,
                        port_mappings_str
                    ))
                    
                except Exception as e:
                    print(f"Error processing container {container.name}: {e}", flush=True)
                    continue
            
            conn.commit()
            print(f"✓ Collected status for {len(clarionchain_containers)} containers", flush=True)
            
        except Exception as e:
            print(f"Error collecting container status: {e}", flush=True)
            if conn:
                conn.rollback()
        finally:
            if cur:
                cur.close()
