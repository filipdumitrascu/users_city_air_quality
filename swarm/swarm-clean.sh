#!/bin/bash
# CityAirQ - Stop Docker Swarm Stack

set -e

cd "$(dirname "$0")/.."

echo "  CityAirQ - Removing Swarm Stack"
echo ""

# Check if Swarm is active
if ! docker info --format '{{.Swarm.LocalNodeState}}' | grep -q "active"; then
    echo "Docker Swarm is not active"
    exit 0
fi

# Check if stack exists
if ! docker stack ls | grep -q "cityairq"; then
    echo "CityAirQ stack is not deployed. Nothing to stop."
    exit 0
fi

echo "Remove docker images..."
docker rmi -f \
    cityairq-database-service:latest \
    cityairq-gateway:latest \
    cityairq-user-profile-service:latest \
    cityairq-ingest-service:latest \
    cityairq-data-provider-service:latest \
    cityairq-react-client:latest \
    2>/dev/null || true

echo "Removing CityAirQ stack..."
docker stack rm cityairq

echo ""
echo "Waiting for stack removal..."
sleep 10

# Wait for all services to be removed
while docker stack ps cityairq 2>/dev/null | grep -q "Running\|Starting"; do
    printf '.'
    sleep 2
done

echo ""
echo "Stack removed!"
echo ""
echo " Stack status:"
docker stack ls
echo ""
echo " To redeploy:"
echo "   ./swarm/swarm-deploy.sh"
echo ""
echo " To leave Swarm:"
echo "   docker swarm leave --force"
echo ""
