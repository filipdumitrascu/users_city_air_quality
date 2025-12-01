#!/bin/bash
# ==================================================
# CityAirQ - Docker Swarm Stack Deployment
# ==================================================

set -e

cd "$(dirname "$0")/.."

echo "============================================================"
echo "  CityAirQ - Deploying Stack to Docker Swarm"
echo "============================================================"
echo ""

# Check if Swarm is initialized
if ! docker info --format '{{.Swarm.LocalNodeState}}' | grep -q "active"; then
    echo "ERROR: Docker Swarm is not initialized!"
    echo "Run: ./scripts/swarm-init.sh first"
    exit 1
fi

# Build images with correct context
echo "Step 1: Building Docker images..."
echo ""

echo "Building Database Service..."
docker build -t cityairq-database-service:latest \
  -f microservices/database_service/Dockerfile \
  . 

echo ""
echo "Building Gateway..."
docker build -t cityairq-gateway:latest \
  -f microservices/client_message_handler/Dockerfile \
  .

echo ""
echo "Building User Profile Service..."
docker build -t cityairq-user-profile-service:latest \
  -f microservices/user_profile_service/Dockerfile \
  .

echo ""
echo "Building React Client..."
docker build -t cityairq-react-client:latest \
  client/

echo ""
echo "All images built successfully"
echo ""

# Deploy stack
echo "Step 2: Deploying stack..."
docker stack deploy -c deploy/docker-stack.yml cityairq

echo ""
echo "Stack deployed!"
echo ""

# Wait for services to start
echo "Waiting for services to start..."
sleep 10

echo ""
echo "============================================================"
echo "  CityAirQ Stack Status"
echo "============================================================"
docker stack services cityairq

echo ""
echo "To view logs:"
echo "  docker service logs cityairq_gateway"
echo "  docker service logs cityairq_database-service"
echo ""
echo "To scale a service:"
echo "  docker service scale cityairq_gateway=10"
echo ""
echo "To remove the stack:"
echo "  docker stack rm cityairq"
echo ""
