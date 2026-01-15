#!/usr/bin/env python3
"""
Port finder utility - Automatically finds available ports and configures the application.
"""

import socket
import os
import json
from pathlib import Path

# Default ports we want to use
DEFAULT_PORTS = {
    'nginx': 80,
    'postgres': 5432,
    'grafana': 3001,
    'prometheus': 9090
}

def is_port_available(port, host='0.0.0.0'):
    """Check if a port is available"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind((host, port))
            return True
    except OSError:
        return False

def find_available_port(start_port, max_attempts=100, preferred_alternatives=None):
    """Find the next available port starting from start_port"""
    # Try preferred alternatives first (for common ports like 80)
    if preferred_alternatives:
        for alt_port in preferred_alternatives:
            if is_port_available(alt_port):
                return alt_port
    
    # Then try incrementing from start_port
    for offset in range(max_attempts):
        port = start_port + offset
        if is_port_available(port):
            return port
    return None

def find_all_ports():
    """Find available ports for all services"""
    ports = {}
    
    # Preferred alternatives for common ports
    port_alternatives = {
        'nginx': [8080, 8000, 8888],  # Common web server alternatives
        'postgres': [5433, 5434, 5435],
        'grafana': [3002, 3003, 3004],
        'prometheus': [9091, 9092, 9093]
    }
    
    for service, default_port in DEFAULT_PORTS.items():
        if is_port_available(default_port):
            ports[service] = default_port
            print(f"✓ Port {default_port} available for {service}")
        else:
            alternatives = port_alternatives.get(service, [])
            available_port = find_available_port(default_port, preferred_alternatives=alternatives)
            if available_port:
                ports[service] = available_port
                print(f"⚠ Port {default_port} in use, using {available_port} for {service}")
            else:
                print(f"✗ Could not find available port for {service}")
                return None
    
    return ports

def create_port_config(ports):
    """Create .ports.json file with port configuration"""
    config_file = Path('.ports.json')
    with open(config_file, 'w') as f:
        json.dump(ports, f, indent=2)
    print(f"\n✓ Port configuration saved to {config_file}")

def update_env_file(ports):
    """Update .env file with port information"""
    env_file = Path('.env')
    env_content = []
    
    # Read existing .env if it exists
    if env_file.exists():
        with open(env_file, 'r') as f:
            env_content = f.readlines()
    
    # Update or add port-related variables
    port_vars = {
        'NGINX_PORT': ports.get('nginx', 80),
        'POSTGRES_PORT': ports['postgres'],
        'GRAFANA_PORT': ports['grafana'],
        'PROMETHEUS_PORT': ports['prometheus']
    }
    
    # Remove existing port variables
    env_content = [line for line in env_content if not any(
        line.startswith(f"{key}=") for key in port_vars.keys()
    )]
    
    # Add new port variables
    for key, value in port_vars.items():
        env_content.append(f"{key}={value}\n")
    
    with open(env_file, 'w') as f:
        f.writelines(env_content)
    
    print(f"✓ Updated {env_file} with port configuration")

def main():
    print("Port Finder - Checking for available ports...\n")
    
    ports = find_all_ports()
    
    if not ports:
        print("\n✗ Failed to find available ports. Please free up some ports and try again.")
        return 1
    
    create_port_config(ports)
    update_env_file(ports)
    
    print("\n" + "="*50)
    print("Port Configuration:")
    print("="*50)
    for service, port in ports.items():
        print(f"  {service:15} → localhost:{port}")
    print("="*50)
    print("\n✓ Port configuration complete!")
    print("\nYou can now run: docker-compose up -d")
    
    return 0

if __name__ == '__main__':
    exit(main())
