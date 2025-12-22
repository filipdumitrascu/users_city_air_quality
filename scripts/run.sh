#!/bin/bash
# CityAirQ - Start All Services

set -e  # Exit on error

echo "Starting CityAirQ services..."
echo ""

# Navigate to project root
cd "$(dirname "$0")/.."

# Check if .env exists
if [ ! -f .env ]; then
    echo ".env file not found!"
    echo "Creating from .env.example..."
    cp .env.example .env
    echo ".env created. Please review and update if needed."
    echo ""
fi

# Start services
echo " Starting Docker containers..."
docker compose -f deploy/docker-compose.dev.yml up -d

echo ""
echo "Waiting for services to be ready..."
echo ""

# Function for waiting with timeout
wait_for_service() {
    local name=$1
    local check_command=$2
    local timeout=${3:-60}
    local elapsed=0
    
    echo -n "Waiting for $name..."
    while [ $elapsed -lt $timeout ]; do
        if eval "$check_command" > /dev/null 2>&1; then
            echo " Ready!"
            return 0
        fi
        printf '.'
        sleep 2
        elapsed=$((elapsed + 2))
    done
    echo " Timeout (continuing anyway)"
    return 1
}

# Wait for infrastructure
wait_for_service "PostgreSQL" \
    "docker exec cityairq-postgres pg_isready -U cityairq_user" 30

wait_for_service "Zookeeper" \
    "docker exec cityairq-zookeeper nc -z localhost 2181" 20

wait_for_service "Kafka" \
    "docker exec cityairq-kafka kafka-broker-api-versions --bootstrap-server localhost:9092" 40

wait_for_service "Redis" \
    "docker exec cityairq-redis redis-cli -a redis_password_2025 ping" 20

wait_for_service "QuestDB" \
    "curl -sf http://localhost:9000" 40

wait_for_service "Keycloak" \
    "curl -sf http://localhost:8080/health/ready" 60

# Wait for backend services
wait_for_service "Database Service" \
    "curl -sf http://localhost:8002/health" 40

wait_for_service "Gateway" \
    "curl -sf http://localhost:8001/health" 30

wait_for_service "Ingest Service" \
    "curl -sf http://localhost:8003/health" 30

wait_for_service "Data Provider" \
    "curl -sf http://localhost:8004/health" 30

# Wait for frontend
wait_for_service "React Client" \
    "curl -sf http://localhost:3000/health" 20

echo ""
echo "   All Services Running!"
echo ""
echo "   Frontend:"
echo "   React Client:        http://localhost:3000"
echo "   Keycloak Admin:      http://localhost:8080 (admin/admin)"
echo ""
echo "   Backend APIs:"
echo "   Gateway:             http://localhost:8001/docs"
echo "   Database Service:    http://localhost:8002/docs"
echo "   Ingest Service:      http://localhost:8003/docs"
echo "   Data Provider:       http://localhost:8004/docs"
echo ""
echo "   Databases:"
echo "   PostgreSQL:          localhost:5432 (cityairq_user/cityairq_password_2025)"
echo "   QuestDB Console:     http://localhost:9000 (admin/quest)"
echo "   Redis:               localhost:6379 (password: redis_password_2025)"
echo ""
echo "   Message Broker:"
echo "   Kafka:               localhost:9092"
echo ""
echo ""
echo "  View logs: docker compose -f deploy/docker-compose.dev.yml logs -f"
echo "  Stop all: ./scripts/clean.sh"
echo ""
