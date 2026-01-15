#!/bin/bash
# Cleanup script - Removes all ClarionChain containers, volumes, and configuration

set -e

echo "ClarionChain Cleanup"
echo "===================="
echo ""
echo "⚠ WARNING: This will remove all ClarionChain containers, volumes, and configuration!"
echo ""

# Check if Docker Compose is available
if docker compose version &> /dev/null; then
    DOCKER_COMPOSE_CMD="docker compose"
elif command -v docker-compose &> /dev/null; then
    DOCKER_COMPOSE_CMD="docker-compose"
else
    echo "Error: Docker Compose not found"
    exit 1
fi

# Stop and remove containers
echo "1. Stopping and removing containers..."
$DOCKER_COMPOSE_CMD down -v 2>/dev/null || echo "   (No containers to remove)"
echo ""

# Remove any orphaned containers
echo "2. Removing orphaned containers..."
docker ps -a --filter "name=dc_clarionchain" --format "{{.Names}}" | xargs -r docker rm -f 2>/dev/null || true
echo ""

# Remove configuration files
echo "3. Removing configuration files..."
rm -f .env .ports.json
echo "   ✓ Removed .env"
echo "   ✓ Removed .ports.json"
echo ""

# Remove logs
echo "4. Cleaning up logs..."
rm -rf logs/*.log 2>/dev/null || true
echo "   ✓ Logs cleaned"
echo ""

# Remove built images (optional - commented out by default)
# echo "5. Removing built images..."
# docker images --filter "reference=dc_clarionchain-collector" --format "{{.ID}}" | xargs -r docker rmi -f 2>/dev/null || true

echo ""
echo "═══════════════════════════════════════════════════════════"
echo "  ✓ Cleanup complete!"
echo "═══════════════════════════════════════════════════════════"
echo ""
echo "All ClarionChain containers, volumes, and configuration have been removed."
echo "You can now run ./setup.sh for a fresh installation."
echo ""
