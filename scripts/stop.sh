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
echo " To run again: ./scripts/run.sh"
echo " To clean data:  ./scripts/clean.sh"
echo ""
