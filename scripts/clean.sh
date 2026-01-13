#!/bin/bash
# CityAirQ - Clean Containers and Optionally Images

set -e

echo "  CityAirQ- Cleanup"
echo ""

cd "$(dirname "$0")/.."

# Stop and remove containers + volumes
echo "Stopping and removing containers & volumes..."
docker compose -f deploy/docker-compose.dev.yml down -v

echo ""
echo "Containers and volumes removed!"
echo ""

# Ask about images
echo "Do you want to remove built images too?"
echo "This will force rebuild on next start"
read -p "Remove images? (y/n): " -n 1 -r
echo

if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo ""
    echo "Removing built images..."
    
    docker rmi -f \
        deploy-database-service:latest \
        deploy-gateway:latest \
        deploy-user-profile-service:latest \
        deploy-ingest-service:latest \
        deploy-data-provider-service:latest \
        deploy-react-client:latest \
        confluentinc/cp-kafka:7.5.0 \
        confluentinc/cp-zookeeper:7.5.0 \
        postgres:16-alpine \
        quay.io/keycloak/keycloak:23.0 \
        questdb/questdb:7.3.10 \
        redis:7-alpine 
        2>/dev/null || true
    
    echo ""
    echo "Images removed!"
    echo ""

    # Optional: Clean dangling images
    echo "Cleaning dangling images..."
    docker image prune -f
else
    echo ""
    echo "Images kept (faster next startup)"
fi

echo ""
echo " All data removed!"
echo ""
echo " To run fresh: ./scripts/run.sh"
echo ""
