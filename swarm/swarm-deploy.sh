#!/bin/bash
# CityAirQ - Docker Swarm Stack Deployment
set -e

cd "$(dirname "$0")/.."

echo "  CityAirQ - Deploying Stack to Docker Swarm"
echo ""

# Check if Swarm is initialized
if ! docker info --format '{{.Swarm.LocalNodeState}}' | grep -q "active"; then
    echo "ERROR: Docker Swarm is not initialized!"
    echo "Run: ./swarm/swarm-init.sh first"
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
echo "Building Ingest Service..."
docker build -t cityairq-ingest-service:latest \
  -f microservices/ingest_service/Dockerfile \
  .

echo ""
echo "Building Data Provider Service..."
docker build -t cityairq-data-provider-service:latest \
  -f microservices/data_provider_service/Dockerfile \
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
sleep 15

echo ""
echo "  CityAirQ Stack Status"
docker stack services cityairq

echo ""
echo "  Access Points"
echo ""
echo "Frontend:"
echo "  React Client:        http://localhost:3000"
echo "  Keycloak Admin:      http://localhost:8080 (admin/admin)"
echo ""
echo "Backend APIs:"
echo "  Gateway:             http://localhost:8001/docs"
echo "  Database Service:    http://localhost:8002/docs"
echo "  Ingest Service:      http://localhost:8003/docs"
echo "  Data Provider:       http://localhost:8004/docs"
echo ""
echo "Infrastructure:"
echo "  QuestDB Console:     http://localhost:9000 (admin/quest)"
echo "  PostgreSQL:          localhost:5432"
echo "  Redis:               localhost:6379"
echo "  Kafka:               localhost:9092"
echo ""
echo ""
echo "To view logs:"
echo "  docker service logs cityairq_gateway"
echo "  docker service logs cityairq_ingest-service"
echo "  docker service logs cityairq_data-provider-service"
echo ""
echo "To scale a service:"
echo "  docker service scale cityairq_gateway=10"
echo "  docker service scale cityairq_data-provider-service=5"
echo ""
echo "To remove the stack:"
echo "  docker stack rm cityairq"
echo ""
