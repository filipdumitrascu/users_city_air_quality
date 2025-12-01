#!/bin/bash
# ==================================================
# CityAirQ - Start All Services
# ==================================================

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

# Wait for Keycloak
echo "Waiting for Keycloak..."
until curl -sf http://localhost:8080/health/ready > /dev/null 2>&1; do
    printf '.'
    sleep 2
done
echo "Keycloak ready!"


# Wait for PostgreSQL
echo "Waiting for PostgreSQL..."
until docker exec cityairq-postgres pg_isready -U cityairq_user > /dev/null 2>&1; do
    printf '.'
    sleep 2
done
echo "PostgreSQL ready!"


# Wait for Database Service
echo "Waiting for Database Service..."
until curl -sf http://localhost:8002/health > /dev/null 2>&1; do
    printf '.'
    sleep 2
done
echo "Database Service ready!"

# Wait for Kafka
echo "Waiting for Kafka..."
until docker exec cityairq-kafka kafka-broker-api-versions --bootstrap-server localhost:9092 > /dev/null 2>&1; do
    printf '.'
    sleep 2
done
echo "Kafka ready!"

# Wait for Redis
echo "Waiting for Redis..."
until docker exec cityairq-redis redis-cli -a ${REDIS_PASSWORD:-redis_password_2025} ping > /dev/null 2>&1; do
    printf '.'
    sleep 2
done
echo "Redis ready!"

# Wait for Gateway
echo "Waiting for Gateway..."
until curl -sf http://localhost:8001/health > /dev/null 2>&1; do
    printf '.'
    sleep 2
done
echo "Gateway ready!"

# Wait for React Client
echo "Waiting for React Client..."
until curl -sf http://localhost:3000/health > /dev/null 2>&1; do
    printf '.'
    sleep 2
done
echo "React Client ready!"

echo ""
echo "All services are running!"
echo ""
echo "   Access points:"
echo "   Keycloak Admin:      http://localhost:8080 (admin/admin)"
echo "   Gateway Service:     http://localhost:8001"
echo "   Gateway API Docs:    http://localhost:8001/docs"
echo "   Database Service:    http://localhost:8002"
echo "   Database API Docs:   http://localhost:8002/docs"
echo "   PostgreSQL:          localhost:5432 (cityairq_user/cityairq_password_2025)"
echo "   Kafka:               localhost:9092"
echo "   Redis:               localhost:6379 (redis_password_2025)"
echo "   React Client:        http://localhost:3000"
echo ""
echo "  View logs: docker compose -f deploy/docker-compose.dev.yml logs -f"
echo "  Stop all:  ./scripts/stop.sh"
echo ""
