
# Docker Swarm Deployment Guide

Complete guide for deploying CityAirQ on Docker Swarm.

## Overview

Docker Swarm provides:
- **High Availability:** Service replication across nodes
- **Load Balancing:** Built-in ingress load balancer
- **Rolling Updates:** Zero-downtime deployments
- **Service Discovery:** DNS-based service resolution

## Architecture

### Replication Strategy (M2)
```
Gateway:              5 replicas (high traffic)
Database Service:     3 replicas (database access layer)
User Profile Service: 3 replicas (parallel Kafka consumers)
Kafka:                1 replica  (single broker for M2)
PostgreSQL:           1 replica  (stateful, manager node)
Keycloak:             1 replica  (SSO)
Redis:                1 replica  (cache)
Zookeeper:            1 replica  (Kafka coordination)
```

### Network Architecture

- **frontend-network:** Keycloak ↔ Gateway
- **backend-network:** Gateway ↔ Kafka ↔ Services ↔ Redis
- **database-network:** Database Service ↔ PostgreSQL

## Quick Start

### 1. Initialize Swarm (First Time Only)
```bash
./scripts/swarm-init.sh
```

### 2. Deploy Stack
```bash
./scripts/swarm-deploy.sh
```

### 3. Check Status
```bash
./scripts/swarm-status.sh
```

## Detailed Steps

### Initialize Swarm
```bash
docker swarm init
```

For multi-node setup:
```bash
# On manager node
docker swarm init --advertise-addr <MANAGER-IP>

# On worker nodes (use token from manager)
docker swarm join --token <TOKEN> <MANAGER-IP>:2377
```

### Deploy Stack
```bash
docker stack deploy -c deploy/docker-stack.yml cityairq
```

### Monitor Deployment
```bash
# Watch services come online
watch docker stack services cityairq

# View logs
docker service logs -f cityairq_gateway
docker service logs -f cityairq_user-profile-service
```

## Service Management

### Scaling
```bash
# Scale gateway to 10 replicas
docker service scale cityairq_gateway=10

# Scale database service
docker service scale cityairq_database-service=5
```

### Updates (Rolling)
```bash
# Update gateway image
docker service update --image cityairq-gateway:v2 cityairq_gateway

# Update with custom parallelism
docker service update --update-parallelism 3 --update-delay 10s cityairq_gateway
```

### Rollback
```bash
docker service rollback cityairq_gateway
```

## Troubleshooting

### Service not starting
```bash
# Check service status
docker service ps cityairq_gateway

# View logs
docker service logs cityairq_gateway

# Inspect service
docker service inspect cityairq_gateway
```

### Network issues
```bash
# List networks
docker network ls

# Inspect network
docker network inspect cityairq_backend-network
```

### Remove and redeploy
```bash
# Remove stack
docker stack rm cityairq

# Wait for cleanup
sleep 10

# Redeploy
docker stack deploy -c deploy/docker-stack.yml cityairq
```

## Production Considerations (M3)

### Multi-Node Setup

- 3 manager nodes (quorum)
- 5+ worker nodes
- Spread services across availability zones

### Resource Limits

Adjust in docker-stack.yml:
```yaml
deploy:
  resources:
    limits:
      cpus: '2.0'
      memory: 1G
    reservations:
      cpus: '1.0'
      memory: 512M
```

### Secrets Management

Replace environment variables with Docker secrets:
```bash
echo "cityairq_password_2025" | docker secret create postgres_password -
```

### Health Checks

All services include health checks for automatic recovery.

### Logging

Integrate with centralized logging:
- ELK Stack
- Grafana Loki
- CloudWatch

## Cleanup
```bash
# Remove stack
docker stack rm cityairq

# Leave swarm
docker swarm leave --force
```
