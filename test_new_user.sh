#!/bin/bash
# New User Test Script
# Runs cleanup, setup, waits 30 seconds, then shows status

set -e  # Exit on error
set -u  # Exit on undefined variable

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Function to print status
print_status() {
    echo -e "${BLUE}==>${NC} $1"
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

# Main execution
echo ""
echo "═══════════════════════════════════════════════════════════"
echo "  ClarionChain New User Test"
echo "═══════════════════════════════════════════════════════════"
echo ""

# Step 1: Cleanup
print_status "Running cleanup..."
if [ ! -f "./cleanup.sh" ]; then
    echo "Error: cleanup.sh not found!"
    exit 1
fi
bash ./cleanup.sh
print_success "Cleanup completed"

echo ""

# Step 2: Setup
print_status "Running setup..."
if [ ! -f "./setup.sh" ]; then
    echo "Error: setup.sh not found!"
    exit 1
fi
bash ./setup.sh
print_success "Setup completed"

echo ""

# Step 3: Wait for services
print_status "Waiting 30 seconds for services to initialize..."
sleep 30
print_success "Wait completed"

echo ""

# Step 4: Status
print_status "Checking service status..."
if [ ! -f "./status.sh" ]; then
    echo "Error: status.sh not found!"
    exit 1
fi
bash ./status.sh
print_success "Status check completed"

echo ""
echo "═══════════════════════════════════════════════════════════"
echo "  ${GREEN}✓ New User Test Complete!${NC}"
echo "═══════════════════════════════════════════════════════════"
echo ""
