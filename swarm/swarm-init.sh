#!/bin/bash
# ==================================================
# CityAirQ - Docker Swarm Initialization
# ==================================================

set -e

echo "============================================================"
echo "  CityAirQ - Docker Swarm Setup"
echo "============================================================"
echo ""

# Check if this node is a swarm manager
SWARM_STATUS=$(docker info --format '{{.Swarm.LocalNodeState}}' 2>/dev/null || echo "inactive")
IS_MANAGER=$(docker info --format '{{.Swarm.ControlAvailable}}' 2>/dev/null || echo "false")

if [ "$SWARM_STATUS" = "active" ] && [ "$IS_MANAGER" = "true" ]; then
    echo "Docker Swarm is already initialized (this node is a manager)"
    echo ""
    docker node ls
else
    if [ "$SWARM_STATUS" = "active" ]; then
        echo "This node is part of a swarm but NOT a manager!"
        echo "Leaving current swarm..."
        docker swarm leave --force
        echo ""
    fi
    
    echo "Initializing Docker Swarm..."
    docker swarm init
    echo " Docker Swarm initialized"
fi

echo ""
echo "============================================================"
echo "Swarm Status:"
echo "  State: $(docker info --format '{{.Swarm.LocalNodeState}}')"
echo "  Manager: $(docker info --format '{{.Swarm.ControlAvailable}}')"
echo ""
echo "Nodes:"
docker node ls
echo ""
echo "============================================================"
echo "   Swarm ready for deployment!"
echo ""
echo "  To deploy the stack:"
echo "    ./swarm/swarm-deploy.sh"
echo ""
echo "  To leave swarm (cleanup):"
echo "    docker swarm leave --force"
echo "============================================================"
