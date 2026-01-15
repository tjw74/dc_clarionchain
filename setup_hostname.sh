#!/bin/bash
# Setup script for configuring local hostname access

set -e

echo "ClarionChain Hostname Setup"
echo "==========================="
echo ""

HOSTNAME="clarionchain.local"
IP="127.0.0.1"

# Get nginx port from .ports.json if available
if [ -f .ports.json ] && command -v python3 &> /dev/null; then
    NGINX_PORT=$(python3 -c "import json; print(json.load(open('.ports.json')).get('nginx', 80))" 2>/dev/null || echo "80")
else
    NGINX_PORT=${NGINX_PORT:-80}
fi

# Check if running as root for /etc/hosts modification
if [ "$EUID" -eq 0 ]; then
    IS_ROOT=true
else
    IS_ROOT=false
fi

# Function to add hostname to /etc/hosts
add_to_hosts() {
    if grep -q "$HOSTNAME" /etc/hosts 2>/dev/null; then
        echo "✓ $HOSTNAME already exists in /etc/hosts"
    else
        echo "$IP    $HOSTNAME" | sudo tee -a /etc/hosts > /dev/null
        echo "✓ Added $HOSTNAME to /etc/hosts"
    fi
}

# Check OS and setup method
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    echo "Detected: Linux"
    echo ""
    
    # Check for Avahi (mDNS)
    if command -v avahi-daemon &> /dev/null; then
        echo "✓ Avahi is installed (mDNS support available)"
        
        # Try to create Avahi service file (like Umbrel/Start9)
        AVAHI_SERVICE_FILE="/etc/avahi/services/clarionchain.service"
        if [ "$IS_ROOT" = true ] || sudo -n true 2>/dev/null; then
            echo "Creating Avahi service file (like Umbrel/Start9)..."
            sudo tee "$AVAHI_SERVICE_FILE" > /dev/null <<EOF
<?xml version="1.0" standalone='no'?>
<!DOCTYPE service-group SYSTEM "avahi-service.dtd">
<service-group>
  <name replace-wildcards="yes">ClarionChain</name>
  <service>
    <type>_http._tcp</type>
    <port>${NGINX_PORT}</port>
    <txt-record>path=/</txt-record>
  </service>
</service-group>
EOF
            if [ $? -eq 0 ]; then
                echo "✓ Avahi service file created"
                sudo systemctl restart avahi-daemon 2>/dev/null && echo "✓ Avahi daemon restarted" || echo "  (Avahi will pick up changes automatically)"
                echo "  $HOSTNAME should now work via mDNS (like Umbrel/Start9)"
            fi
        else
            echo "  $HOSTNAME should work automatically via mDNS"
            echo "  (Cannot create Avahi service file - need sudo)"
        fi
        echo ""
    else
        echo "⚠ Avahi not found. Installing for .local hostname support..."
        echo "  (This requires sudo privileges)"
        echo ""
        
        if [ "$IS_ROOT" = true ] || sudo -n true 2>/dev/null; then
            # Try to install Avahi
            if command -v apt-get &> /dev/null; then
                sudo apt-get update -qq && sudo apt-get install -y avahi-daemon avahi-utils 2>/dev/null || echo "  Could not install Avahi automatically"
            elif command -v yum &> /dev/null; then
                sudo yum install -y avahi avahi-tools 2>/dev/null || echo "  Could not install Avahi automatically"
            elif command -v dnf &> /dev/null; then
                sudo dnf install -y avahi avahi-tools 2>/dev/null || echo "  Could not install Avahi automatically"
            fi
        else
            echo "  Please install Avahi manually:"
            echo "    sudo apt-get install avahi-daemon avahi-utils"
            echo "    (or equivalent for your distribution)"
            echo ""
        fi
    fi
    
    # Add to /etc/hosts as fallback
    echo "Adding to /etc/hosts as fallback..."
    if [ "$IS_ROOT" = true ]; then
        add_to_hosts
    elif sudo -n true 2>/dev/null; then
        add_to_hosts
    else
        echo "⚠ Cannot modify /etc/hosts (need sudo)"
        echo "  Please add this line manually to /etc/hosts:"
        echo "  $IP    $HOSTNAME"
        echo ""
    fi

elif [[ "$OSTYPE" == "darwin"* ]]; then
    echo "Detected: macOS"
    echo "✓ macOS has built-in Bonjour support for .local hostnames"
    echo ""
    add_to_hosts

elif [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
    echo "Detected: Windows"
    echo "⚠ Windows requires manual /etc/hosts configuration"
    echo "  Please add this line to C:\\Windows\\System32\\drivers\\etc\\hosts:"
    echo "  $IP    $HOSTNAME"
    echo ""

else
    echo "Unknown OS: $OSTYPE"
    echo "Please manually add to hosts file:"
    echo "  $IP    $HOSTNAME"
    echo ""
fi

echo "═══════════════════════════════════════════════════════════"
echo "  ✓ Hostname setup complete!"
echo "═══════════════════════════════════════════════════════════"
echo ""
echo "You can now access ClarionChain at:"
echo "  → http://$HOSTNAME"
echo ""
echo "Note: If .local doesn't work, try:"
echo "  → http://localhost"
echo ""
