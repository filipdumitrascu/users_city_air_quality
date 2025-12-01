#!/bin/bash
# ==================================================
# CityAirQ - Docker Swarm Stack Removal
# ==================================================

set -e

cd "$(dirname "$0")/.."

echo "============================================================"
echo "  CityAirQ - Stopping Docker Swarm Stack"
echo "============================================================"
echo ""

# Check if Swarm is initialized
SWARM_STATUS=$(docker info --format '{{.Swarm.LocalNodeState}}' 2>/dev/null || echo "inactive")

if [ "$SWARM_STATUS" != "active" ]; then
    echo "⚠ Docker Swarm is not active. Nothing to stop."
    exit 0
fi

# Check if stack exists
if ! docker stack ls | grep -q "cityairq"; then
    echo "⚠ CityAirQ stack is not deployed. Nothing to stop."
    exit 0
fi

echo "Step 1: Removing CityAirQ stack..."
docker stack rm cityairq

echo ""
echo "Waiting for stack removal to complete..."
echo "(This may take 10-20 seconds)"

# Wait for services to be removed
WAIT_COUNT=0
MAX_WAIT=30

while docker stack ps cityairq 2>/dev/null | grep -q "cityairq"; do
    echo -n "."
    sleep 1
    WAIT_COUNT=$((WAIT_COUNT + 1))
    
    if [ $WAIT_COUNT -ge $MAX_WAIT ]; then
        echo ""
        echo "⚠ Stack removal is taking longer than expected..."
        echo "Some containers may still be shutting down."
        break
    fi
done

echo ""
echo "✓ Stack removed!"
echo ""

# Show remaining swarm resources
echo "Remaining Swarm Resources:"
echo ""

echo "Services:"
SERVICES=$(docker service ls --format "{{.Name}}" 2>/dev/null | wc -l)
if [ "$SERVICES" -eq 0 ]; then
    echo "  None (all cleaned up)"
else
    docker service ls
fi

echo ""
echo "Networks:"
NETWORKS=$(docker network ls --filter "driver=overlay" --format "{{.Name}}" | grep -v "ingress" | wc -l)
if [ "$NETWORKS" -eq 0 ]; then
    echo "  None (overlay networks cleaned up)"
else
    docker network ls --filter "driver=overlay" | grep -v "ingress"
fi

echo ""
echo "Volumes (persistent data):"
docker volume ls --filter "label=com.docker.stack.namespace=cityairq"

echo ""
echo "============================================================"
echo " CityAirQ Stack Stopped"
echo "============================================================"
echo ""
echo "To remove persistent data (volumes):"
echo "  docker volume rm cityairq_keycloak-data cityairq_postgres-data cityairq_redis-data"
echo ""
echo "To leave swarm completely:"
echo "  docker swarm leave --force"
echo ""
echo "To redeploy:"
echo "  ./swarm/swarm-deploy.sh"
echo ""
