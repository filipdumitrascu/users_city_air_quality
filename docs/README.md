# CityAirQ - Quick Setup Guide

Get CityAirQ running in 5 minutes.

---

## Prerequisites

- Docker + Docker Compose installed
- 8GB RAM available
- Ports free: 8080, 8001, 8002, 5432, 9092, 2181

---

## Quick Start

```bash
# 1. Clone and enter project
cd city_air_quality_with_users

# 2. Make scripts executable
chmod +x scripts/*.sh

# 3. Start everything
./scripts/start.sh
```

**Wait 90-120 seconds** for all services to initialize. The script will show progress for each service.

---

## Access Services

| Service | URL | Credentials |
|---------|-----|-------------|
| Keycloak Admin | http://localhost:8080 | admin / admin |
| Gateway API | http://localhost:8001/docs | - |
| Database API | http://localhost:8002/docs | - |
| PostgreSQL | localhost:5432 | cityairq_user / cityairq_password_2025 |
| Kafka Broker | localhost:9092 | - |

---

## Test Your Setup

### Step 1: Verify All Services Running

```bash
# Check health endpoints
curl http://localhost:8001/health  # Gateway
curl http://localhost:8002/health  # Database Service

# Check Kafka topic exists
docker exec cityairq-kafka kafka-topics \
  --list \
  --bootstrap-server localhost:9092
# Should show: user_topic
```

### Step 2: End-to-End Test (Gateway → Kafka → User-Profile-Service → Database)

**Simulate user registration:**
```bash
curl -X POST http://localhost:8001/events/simulate/user-registered \
  -H "Content-Type: application/json" \
  -d '{
    "keycloak_id": "e2e-test-user-001",
    "email": "e2etest@cityairq.com",
    "username": "e2etest",
    "first_name": "End-to-End",
    "last_name": "Test",
    "role": "viewer",
    "email_verified": true
  }'
```

Expected response:
```json
{
  "status": "accepted",
  "message": "USER_REGISTERED event published to Kafka",
  "event_id": "...",
  "keycloak_id": "e2e-test-user-001"
}
```

**Verify user created in database:**
```bash
# Wait 2 seconds for processing
sleep 2

# Check user exists
curl http://localhost:8002/users/keycloak/e2e-test-user-001
```

Should return the created user with profile.

**Check processing logs:**
```bash
docker compose -f deploy/docker-compose.dev.yml logs user-profile-service | tail -20
```

Expected output:
```
user-profile-service | INFO - Received message: event_type=USER_REGISTERED
user-profile-service | INFO - User created: e2e-test-user-001
user-profile-service | INFO - Event processed successfully
```

### Step 3: Test User Login Event

```bash
curl -X POST http://localhost:8001/events/simulate/user-login \
  -H "Content-Type: application/json" \
  -d '{
    "keycloak_id": "e2e-test-user-001"
  }'

# Wait 2 seconds
sleep 2

# Verify last_login updated
curl http://localhost:8002/users/keycloak/e2e-test-user-001 | grep last_login
```

### Step 4: Test Role Update

```bash
curl -X POST http://localhost:8001/events/simulate/role-updated \
  -H "Content-Type: application/json" \
  -d '{
    "keycloak_id": "e2e-test-user-001",
    "new_role": "editor"
  }'

# Wait 2 seconds
sleep 2

# Verify role changed
curl http://localhost:8002/users/keycloak/e2e-test-user-001 | grep role
# Should show "role": "editor"
```

## Common Commands

```bash
# Start all services
./scripts/start.sh

# Stop all services
./scripts/stop.sh

# Reset all data (WARNING: deletes everything)
./scripts/reset.sh

# View logs
docker compose -f deploy/docker-compose.dev.yml logs -f

# View specific service logs
docker compose -f deploy/docker-compose.dev.yml logs -f database-service
```

---

## Troubleshooting

**Services won't start?**
```bash
# Check what's using ports
sudo lsof -i :8080  # Keycloak
sudo lsof -i :8001  # Gateway
sudo lsof -i :8002  # Database Service
sudo lsof -i :5432  # PostgreSQL
sudo lsof -i :9092  # Kafka
sudo lsof -i :2181  # Zookeeper

# Reset everything
./scripts/reset.sh
./scripts/start.sh
```

**Kafka not starting?**
```bash
# Check Zookeeper logs
docker compose -f deploy/docker-compose.dev.yml logs zookeeper

# Check Kafka logs
docker compose -f deploy/docker-compose.dev.yml logs kafka

# Verify Kafka is accessible
docker exec cityairq-kafka kafka-broker-api-versions --bootstrap-server localhost:9092
```

**Events not being processed?**
```bash
# Check Gateway logs (producer)
docker compose -f deploy/docker-compose.dev.yml logs gateway

# Check User-Profile-Service logs (consumer)
docker compose -f deploy/docker-compose.dev.yml logs user-profile-service

# Check if topic exists
docker exec cityairq-kafka kafka-topics --list --bootstrap-server localhost:9092

# Check consumer group status
docker exec cityairq-kafka kafka-consumer-groups \
  --bootstrap-server localhost:9092 \
  --describe \
  --group user-profile-service-group
```

**User not created in database?**
```bash
# 1. Check if event was published
docker compose -f deploy/docker-compose.dev.yml logs gateway | grep "Published event"

# 2. Check if event was consumed
docker compose -f deploy/docker-compose.dev.yml logs user-profile-service | grep "Received message"

# 3. Check if database call succeeded
docker compose -f deploy/docker-compose.dev.yml logs user-profile-service | grep "User created"

# 4. Verify PostgreSQL has the user
curl http://localhost:8002/users
```

**Database Service unreachable?**
```bash
# Check Database Service logs
docker compose -f deploy/docker-compose.dev.yml logs database-service

# Check PostgreSQL
docker compose -f deploy/docker-compose.dev.yml logs postgres

# Test direct connection
curl http://localhost:8002/health
```
