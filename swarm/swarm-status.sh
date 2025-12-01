#!/bin/bash
# ==================================================
# CityAirQ - Docker Swarm Status
# ==================================================

echo "============================================================"
echo "  CityAirQ - Swarm Stack Status"
echo "============================================================"
echo ""

echo "Nodes:"
docker node ls
echo ""

echo "Services:"
docker stack services cityairq
echo ""

echo "Tasks (Running Containers):"
docker stack ps cityairq --no-trunc
echo ""

echo "Networks:"
docker network ls --filter "label=com.docker.stack.namespace=cityairq"
echo ""

echo "Volumes:"
docker volume ls --filter "label=com.docker.stack.namespace=cityairq"
echo ""
