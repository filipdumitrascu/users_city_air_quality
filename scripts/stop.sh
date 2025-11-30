#!/bin/bash
# ==================================================
# CityAirQ - Stop All Services
# ==================================================

set -e

echo "Stopping CityAirQ services..."
echo ""

# Navigate to project root
cd "$(dirname "$0")/.."

# Stop all containers
docker compose -f deploy/docker-compose.dev.yml down

echo ""
echo " All services stopped!"
echo ""
echo " To start again: ./scripts/start.sh"
echo " To reset data:  ./scripts/reset.sh"
echo ""
