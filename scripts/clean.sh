#!/bin/bash
# ==================================================
# CityAirQ - Reset All Data
# ==================================================

set -e

echo " Resetting CityAirQ (removing all data)..."
echo ""
echo " WARNING: This will delete all database data and volumes!"
read -p "Are you sure? (y/N): " -n 1 -r
echo ""

if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Reset cancelled."
    exit 1
fi

# Navigate to project root
cd "$(dirname "$0")/.."

# Stop and remove all containers, networks, and volumes
echo "Stopping containers and removing volumes..."
docker compose -f deploy/docker-compose.dev.yml down -v

echo "Removing Kafka topics (if any exist)..."
docker volume prune -f

echo ""
echo " All data removed!"
echo ""
echo " To run fresh: ./scripts/run.sh"
echo ""
