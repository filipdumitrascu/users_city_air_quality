# Docker Swarm Deployment

Production deployment configuration using Docker Swarm for container orchestration.

## Purpose

Docker Swarm provides:
- High availability through service replication
- Load balancing across replicas
- Rolling updates with zero downtime
- Service discovery and networking
- Health monitoring and auto-recovery

## Architecture

### Replication Strategy

```
Gateway:              5 replicas (high traffic API entry point)
Database Service:     3 replicas (database access layer)
User Profile Service: 3 replicas (parallel Kafka consumers)
Ingest Service:       3 replicas (preprocess sensor's data)
Data Provider Service 3 replicas (prepares data for display)
Kafka:                1 replica (single broker)
PostgreSQL:           1 replica (stateful, pinned to manager)
QuestDB               1 replica (pollution information)
Keycloak:             1 replica (SSO)
Redis:                1 replica (cache)
Zookeeper:            1 replica (Kafka coordination)
React Client:         3 replicas (frontend serving)
```

### Networks

- frontend-network: React Client, Gateway, Keycloak
- backend-network: Gateway, Kafka, Services, Redis
- database-network: Database Service, PostgreSQL

## Commands

### Initialize Swarm

```bash
# First time setup
./swarm/swarm-init.sh

# Or manually
docker swarm init
```

### Deploy Stack

```bash
# Deploy all services
./swarm/swarm-deploy.sh

# Or manually
docker stack deploy -c deploy/docker-stack.yml cityairq
```

### Monitor Deployment

```bash
# Check status
./swarm/swarm-status.sh

# View services
docker stack services cityairq

# View tasks (running containers)
docker stack ps cityairq

# View service logs
docker service logs cityairq_gateway -f
docker service logs cityairq_database-service -f
```

### Stop Stack

```bash
# Remove stack
./swarm/swarm-stop.sh

# Or manually
docker stack rm cityairq
```

### Scaling Services

```bash
# Scale gateway to 10 replicas
docker service scale cityairq_gateway=10

# Scale database service
docker service scale cityairq_database-service=5

# Scale user profile service for more Kafka consumers
docker service scale cityairq_user-profile-service=5
```

### Update Services

```bash
# Rolling update with new image
docker service update --image cityairq-gateway:v2 cityairq_gateway

# Update with custom parallelism
docker service update \
  --update-parallelism 2 \
  --update-delay 10s \
  cityairq_gateway

# Rollback to previous version
docker service rollback cityairq_gateway
```

## Configuration

### Resource Limits

Defined in docker-stack.yml:

```yaml
deploy:
  resources:
    limits:
      cpus: '1.0'
      memory: 1G
    reservations:
      cpus: '0.5'
      memory: 512M
```

### Update Strategy

```yaml
deploy:
  update_config:
    parallelism: 2      # Update 2 at a time
    delay: 10s          # Wait 10s between batches
    failure_action: rollback
```

### Placement Constraints

```yaml
deploy:
  placement:
    constraints:
      - node.role == manager  # Only on manager nodes
```

## Multi-Node Setup

### Add Worker Nodes

```bash
# On manager node, get join token
docker swarm join-token worker

# On worker node, join swarm
docker swarm join --token TOKEN MANAGER_IP:2377
```

### Add Manager Nodes

```bash
# On manager node, get join token
docker swarm join-token manager

# On new manager node, join swarm
docker swarm join --token TOKEN MANAGER_IP:2377
```

### View Nodes

```bash
# List all nodes
docker node ls

# Inspect node
docker node inspect NODE_ID

# Promote worker to manager
docker node promote NODE_ID

# Demote manager to worker
docker node demote NODE_ID
```

## Monitoring

### Service Health

```bash
# Check service replicas
docker service ls

# View service details
docker service inspect cityairq_gateway

# View service logs
docker service logs --tail 100 cityairq_gateway
```

### Node Health

```bash
# Check node status
docker node ls

# View node resource usage
docker node ps NODE_ID
```

### Stack Resources

```bash
# View networks
docker network ls --filter label=com.docker.stack.namespace=cityairq

# View volumes
docker volume ls --filter label=com.docker.stack.namespace=cityairq
```

## Troubleshooting

### Service not starting

```bash
# View service tasks (including failed)
docker service ps --no-trunc cityairq_gateway

# Check logs
docker service logs cityairq_gateway

# Inspect service
docker service inspect cityairq_gateway
```

### Network issues

```bash
# List overlay networks
docker network ls --filter driver=overlay

# Inspect network
docker network inspect cityairq_backend-network

# Test connectivity between services
docker exec CONTAINER_ID ping SERVICE_NAME
```

### Rolling back failed update

```bash
# Automatic rollback (if configured)
docker service update --rollback cityairq_gateway

# Manual rollback to specific version
docker service update --image cityairq-gateway:v1 cityairq_gateway
```

### Node unavailable

```bash
# Check node status
docker node ls

# Drain node (move services away)
docker node update --availability drain NODE_ID

# Make node active again
docker node update --availability active NODE_ID
```

## Files

### docker-stack.yml

Production stack definition with:
- Service definitions for all 9 components
- Network configuration (3 overlay networks)
- Volume definitions for persistent data
- Resource limits and reservations
- Health checks
- Update strategies
- Placement constraints

### swarm-init.sh

Initializes Docker Swarm cluster:
- Checks if already initialized
- Handles worker nodes in existing swarm
- Auto-cleanup and re-init if needed

### swarm-deploy.sh

Deploys CityAirQ stack:
- Builds all Docker images
- Deploys stack from docker-stack.yml
- Waits for services to start
- Shows deployment status

### swarm-status.sh

Shows stack status:
- Lists all nodes
- Shows service status and replicas
- Displays running tasks
- Shows networks and volumes

### swarm-stop.sh

Removes CityAirQ stack:
- Stops all services
- Removes stack
- Shows remaining resources
- Preserves volumes (data safety)

## Production Considerations

### Security

Before production:
1. Enable Docker TLS for Swarm communication
2. Use Docker secrets for sensitive data
3. Configure firewall rules (ports 2377, 7946, 4789)
4. Enable audit logging
5. Use private Docker registry

### High Availability

Recommended setup:
- 3 manager nodes (quorum)
- 5+ worker nodes
- Spread across availability zones
- External load balancer

### Monitoring

Integrate with:
- Prometheus (metrics collection)
- Grafana (visualization)
- ELK Stack (centralized logging)
- Alerting system

### Backup

Regular backups of:
- PostgreSQL data
- Keycloak configuration
- Docker secrets
- Stack configurations

## Performance Tuning

### Increase Replicas

```bash
# For high traffic
docker service scale cityairq_gateway=20

# For more Kafka throughput
docker service scale cityairq_user-profile-service=10
```

### Resource Allocation

Adjust limits in docker-stack.yml based on load testing.

### Network Performance

Use overlay network encryption selectively (performance trade-off).

## References

- Docker Swarm Documentation: https://docs.docker.com/engine/swarm/
- Docker Stack Deploy: https://docs.docker.com/engine/reference/commandline/stack_deploy/
- Swarm Mode Overview: https://docs.docker.com/engine/swarm/key-concepts/
