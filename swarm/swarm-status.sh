#!/bin/bash
# CityAirQ - Docker Swarm Status

cd "$(dirname "$0")/.."

echo "  CityAirQ M3 - Swarm Status"
echo ""

# Check if Swarm is active
if ! docker info --format '{{.Swarm.LocalNodeState}}' | grep -q "active"; then
    echo "Docker Swarm is not active"
    echo ""
    echo "To initialize Swarm:"
    echo "   ./swarm/swarm-init.sh"
    exit 1
fi

echo "Docker Swarm is active"
echo ""

# Show node info
echo "Swarm Nodes:"
docker node ls
echo ""

# Check if stack exists
if ! docker stack ls | grep -q "cityairq"; then
    echo "CityAirQ stack not deployed"
    echo ""
    echo " To deploy:"
    echo "   ./swarm/swarm-deploy.sh"
    exit 0
fi

# Show stack services
echo "CityAirQ Services:"
docker stack services cityairq
echo ""

# Show detailed service status
echo "Service Details:"
echo ""

for service in \
    cityairq_keycloak \
    cityairq_postgres \
    cityairq_database-service \
    cityairq_gateway \
    cityairq_user-profile-service \
    cityairq_ingest-service \
    cityairq_data-provider-service \
    cityairq_questdb \
    cityairq_react-client \
    cityairq_kafka \
    cityairq_redis \
    cityairq_zookeeper
do
    if docker service ls | grep -q "$service"; then
        replicas=$(docker service ls --format "{{.Name}} {{.Replicas}}" | grep "$service" | awk '{print $2}')
        echo "   $service: $replicas"
    fi
done

echo ""
echo ""
echo "  Useful commands:"
echo "   View service logs:  docker service logs cityairq_gateway -f"
echo "   Scale service:      docker service scale cityairq_gateway=10"
echo "   Update service:     docker service update cityairq_gateway"
echo "   Remove stack:       ./swarm/swarm-clean.sh"
echo ""
