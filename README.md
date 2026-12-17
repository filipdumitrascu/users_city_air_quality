# CityAirQ - Distributed Air Quality Monitoring System

Real-time air quality monitoring platform with microservices architecture, featuring SSO authentication, event-driven messaging, Redis caching, and time-series data storage.

> This is the earlier version from which my bachelor's thesis,
> [city_air_quality](https://github.com/filipdumitrascu/city_air_quality), grew.

![Architecture Diagram](docs/architecture.png)

## Quick Start

### Prerequisites

- Docker 24.0+ with Docker Compose 2.20+
- 8GB RAM available
- Free ports: 3000, 8001-8004, 8080, 5432, 6379, 9000, 9092, 2181, 8812

### Start Services

```bash
# Development (Docker Compose)
chmod +x scripts/*.sh
./scripts/run.sh
./scripts/test.sh

# Production (Docker Swarm)
./swarm/swarm-deploy.sh
docker service scale cityairq_gateway=10
```

### Access Points

| Service | URL | Purpose |
|---------|-----|---------|
| React Client | http://localhost:3000 | Web UI |
| Gateway API | http://localhost:8001/docs | API Gateway |
| Database API | http://localhost:8002/docs | User CRUD + Cache |
| Ingest API | http://localhost:8003/docs | Sensor Data Ingestion |
| Data Provider API | http://localhost:8004/docs | Time-Series Queries |
| Keycloak | http://localhost:8080 | SSO Management |
| QuestDB Console | http://localhost:9000 | Time-Series DB |

Default credentials: admin@cityairq.com / admin123

## REST API Design Principles

### 1. Resource-Oriented Architecture
Each service exposes resources through standard HTTP methods:

```
GET    /users              - List all users
GET    /users/{id}         - Get specific user
POST   /users              - Create user
PUT    /users/{id}         - Update user
DELETE /users/{id}         - Delete user
```

### 2. HTTP Status Codes
Standard status codes for consistent client handling:

- 200 OK - Successful GET/PUT/DELETE
- 201 Created - Successful POST
- 202 Accepted - Async operation accepted
- 400 Bad Request - Validation error
- 401 Unauthorized - Missing/invalid authentication
- 403 Forbidden - Insufficient permissions
- 404 Not Found - Resource not found
- 422 Unprocessable Entity - Semantic validation error (e.g., WHO threshold exceeded)
- 500 Internal Server Error - Server error

### 3. Request/Response Format
All APIs use JSON with consistent structure:

```json
// Success response
{
  "status": "success",
  "data": { ... },
  "count": 10
}

// Error response
{
  "detail": "Error message",
  "error_code": "VALIDATION_ERROR"
}
```

### 4. API Versioning
Currently v1 (implicit). Future versions will use URL path versioning: `/v2/users`

### 5. Authentication & Authorization
- JWT tokens in Authorization header: `Bearer <token>`
- Token obtained from Keycloak OAuth 2.0 endpoint
- Role-based access control (admin, editor, viewer)

### 6. Idempotency
- GET, PUT, DELETE are idempotent
- POST with idempotency key for sensor readings: `reading_id` in request

### 7. Pagination & Filtering
Query parameters for data control:

```
GET /readings?sensor_id=sensor-001&limit=100&offset=0
GET /users?role=admin&active=true
```

### 8. Data Validation
- Pydantic models for request validation
- WHO air quality thresholds enforced:
  - PM10: max 500 µg/m³
  - PM2.5: max 250 µg/m³
  - NO2: max 400 µg/m³

### 9. OpenAPI Documentation
All services provide interactive Swagger docs at `/docs` endpoint.

### 10. CORS & Content Negotiation
- CORS enabled for localhost:3000
- Content-Type: application/json (required for POST/PUT)
- Accept: application/json (default)

## Architecture

### System Components (12 Services)

**Frontend**
- React Client - TypeScript web application

**API Layer (4 REST Services)**
- Gateway Service (8001) - API Gateway + JWT auth + Kafka producer
- Database Service (8002) - User CRUD + Redis caching (40x speedup)
- Ingest Service (8003) - Air quality validation + Kafka publisher
- Data Provider Service (8004) - QuestDB queries + Kafka consumer

**Background Workers**
- User Profile Service - Kafka consumer for user events

**Infrastructure**
- Keycloak - SSO authentication (OAuth 2.0 / OpenID Connect)
- PostgreSQL 16 - User data with SQLAlchemy ORM
- QuestDB 7.3 - Time-series database (100K rows/sec)
- Redis 7 - Caching layer with LRU eviction
- Apache Kafka 3.5 - Event streaming
- Zookeeper - Kafka coordination

### Data Flows

**User Management**
```
React → Gateway (JWT) → Keycloak → Kafka (user_topic) → User Profile Service → Database Service → PostgreSQL
                                                                                       ↓
                                                                                   Redis Cache
```

**Air Quality Pipeline**
```
Sensor → Ingest (WHO validation) → Kafka (sensor_data_topic) → Data Provider → QuestDB → React Client
```

### Communication Patterns

- Synchronous: HTTP REST between services
- Asynchronous: Kafka for event-driven communication
- Caching: Redis for GET requests (5-minute TTL)
- Authentication: JWT tokens validated against Keycloak

## Tech Stack

**Backend**: Python 3.11, FastAPI 0.109, SQLAlchemy 2.0, Pydantic 2.5, kafka-python 2.0, redis-py 5.0

**Frontend**: React 18 with TypeScript, Vite 5, Tailwind CSS

**Databases**: PostgreSQL 16, QuestDB 7.3, Redis 7

**Infrastructure**: Docker 24+, Docker Swarm, Nginx 1.25, Apache Kafka 3.5, Keycloak 23

## Project Structure

```
city_air_quality_with_users/
├── client/                      # React frontend
├── microservices/
│   ├── client_message_handler/  # Gateway (8001)
│   ├── database_service/        # Database API (8002)
│   ├── user_profile_service/    # Kafka consumer
│   ├── ingest_service/          # Ingest API (8003)
│   └── data_provider_service/   # Data Provider API (8004)
├── common/                      # Shared Kafka library
├── config/                      # Keycloak, PostgreSQL, Redis configs
├── deploy/
│   ├── docker-compose.dev.yml   # Development
│   └── docker-stack.yml         # Production (Swarm)
├── scripts/                     # Management scripts
└── swarm/                       # Swarm deployment scripts
```

## Testing

### Automated Tests

```bash
./scripts/test.sh  # 46 tests across all components
```

Tests cover: Keycloak SSO, PostgreSQL, Database Service, Kafka, Redis caching (40x speedup), Gateway, User Profile Service, Ingest Service (WHO validation), QuestDB, Data Provider, End-to-End flows.

### Manual Testing

**User Management Flow**
```bash
TOKEN=$(curl -s -X POST http://localhost:8080/realms/cityairq/protocol/openid-connect/token \
  -d "client_id=cityairq-client" -d "username=admin@cityairq.com" -d "password=admin123" \
  -d "grant_type=password" | jq -r '.access_token')

curl -X POST http://localhost:8001/events/simulate/user-registered \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"keycloak_id":"test-001","email":"test@test.com","username":"test","first_name":"Test","last_name":"User","role":"viewer"}'

sleep 3
curl http://localhost:8002/users/keycloak/test-001
```

**Air Quality Pipeline**
```bash
curl -X POST http://localhost:8003/readings -H "Content-Type: application/json" \
  -d '{"sensor_id":"bucuresti-001","location_lat":44.4268,"location_lon":26.1025,"pm10":45.2,"pm25":22.1,"no2":38.5}'

sleep 5
curl "http://localhost:8004/readings/latest?limit=10"
curl http://localhost:8004/sensors
```

**Redis Caching**
```bash
docker exec cityairq-redis redis-cli -a redis_password_2025 FLUSHDB
time curl http://localhost:8002/users  # Cache MISS
time curl http://localhost:8002/users  # Cache HIT (40x faster)
```

## Configuration

Key environment variables in `.env`:

```bash
# PostgreSQL
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_DB=cityairq
POSTGRES_USER=cityairq_user
POSTGRES_PASSWORD=cityairq_password_2025

# Redis
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_PASSWORD=redis_password_2025

# Kafka
KAFKA_BOOTSTRAP_SERVERS=kafka:29092
KAFKA_USER_TOPIC=user_topic
KAFKA_SENSOR_TOPIC=sensor_data_topic

# QuestDB
QUESTDB_HOST=questdb
QUESTDB_PORT=8812

# Keycloak
KEYCLOAK_SERVER_URL=http://keycloak:8080
KEYCLOAK_REALM=cityairq
KEYCLOAK_CLIENT_ID=cityairq-client
```

## Development

### Local Setup

```bash
# Python service
cd microservices/gateway
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python src/gateway.py

# React client
cd client
npm install
npm run dev
```

### Database Management

```bash
# PostgreSQL
docker exec -it cityairq-postgres psql -U cityairq_user -d cityairq
docker exec cityairq-postgres psql -U cityairq_user -d cityairq -c "SELECT email, role FROM users;"

# QuestDB
open http://localhost:9000
docker exec -it cityairq-questdb psql -h localhost -p 8812 -U admin -d qdb
```

### Kafka Management

```bash
# Topics
docker exec cityairq-kafka kafka-topics --list --bootstrap-server localhost:9092

# Consumer groups
docker exec cityairq-kafka kafka-consumer-groups --describe --group data-provider-group --bootstrap-server localhost:9092

# Read messages
docker exec cityairq-kafka kafka-console-consumer --bootstrap-server localhost:9092 --topic user_topic --from-beginning
```

### Redis Management

```bash
docker exec -it cityairq-redis redis-cli -a redis_password_2025
KEYS *
GET users:all
FLUSHDB
```

## Monitoring

### Logs

```bash
docker compose -f deploy/docker-compose.dev.yml logs -f
docker logs -f cityairq-gateway
docker service logs -f cityairq_gateway  # Swarm
```

### Health Checks

```bash
curl http://localhost:8001/health  # Gateway
curl http://localhost:8002/health  # Database Service
curl http://localhost:8003/health  # Ingest Service
curl http://localhost:8004/health  # Data Provider
```

### Performance

```bash
# Kafka consumer lag
docker exec cityairq-kafka kafka-consumer-groups --describe --group data-provider-group --bootstrap-server localhost:9092

# Redis memory
docker exec cityairq-redis redis-cli -a redis_password_2025 INFO memory

# Container stats
docker stats cityairq-gateway cityairq-database-service
```

## Scaling

### Docker Swarm

```bash
docker service scale cityairq_gateway=10
docker service scale cityairq_database-service=5
docker service scale cityairq_data-provider-service=3
docker service ps cityairq_gateway
```

### Resource Limits

```yaml
services:
  gateway:
    deploy:
      replicas: 10
      resources:
        limits:
          cpus: '0.5'
          memory: 512M
```

## Security

Production checklist:
- Change all default passwords
- Enable HTTPS (Nginx + Let's Encrypt)
- Configure firewall rules
- Enable Keycloak production mode
- Use Docker secrets for credentials
- Enable Redis authentication
- Enable Kafka SASL/SCRAM
- Configure rate limiting
- Set up log aggregation
- Configure backups
- Enable monitoring (Prometheus + Grafana)

Current development credentials (MUST CHANGE):
- Keycloak Admin: admin / admin
- PostgreSQL: cityairq_user / cityairq_password_2025
- QuestDB: admin / quest
- Redis: redis_password_2025
- Test User: admin@cityairq.com / admin123

## Troubleshooting

**Services not starting**
```bash
docker ps -a
docker compose -f deploy/docker-compose.dev.yml logs
./scripts/clean.sh && ./scripts/run.sh
```

**Port conflicts**
```bash
sudo lsof -i :3000
kill -9 <PID>
```

**Database issues**
```bash
docker exec cityairq-postgres pg_isready -U cityairq_user
docker logs cityairq-questdb
```

**Kafka issues**
```bash
docker exec cityairq-kafka kafka-broker-api-versions --bootstrap-server localhost:9092
docker exec cityairq-kafka kafka-consumer-groups --describe --group data-provider-group --bootstrap-server localhost:9092
```

**Redis not caching**
```bash
docker exec cityairq-redis redis-cli -a redis_password_2025 PING
docker exec cityairq-redis redis-cli -a redis_password_2025 KEYS "*"
docker exec cityairq-redis redis-cli -a redis_password_2025 FLUSHDB
```

## Documentation

API documentation available at:
- Gateway: http://localhost:8001/docs
- Database Service: http://localhost:8002/docs
- Ingest Service: http://localhost:8003/docs
- Data Provider: http://localhost:8004/docs

Configuration files:
- Keycloak Realm: config/keycloak/realm-export.json
- PostgreSQL Schema: config/postgres/init-db.sql
- Redis Config: config/redis/redis.conf
- Docker Compose: deploy/docker-compose.dev.yml
- Swarm Stack: deploy/docker-stack.yml

## Educational Context

This project demonstrates:
1. Microservices Architecture (12 services)
2. Event-Driven Design (Kafka)
3. Caching Strategies (Redis 40x speedup)
4. Time-Series Data (QuestDB)
5. SSO Integration (Keycloak)
6. Container Orchestration (Docker Swarm)
7. REST API Design (FastAPI + OpenAPI)
8. Data Validation (Pydantic + WHO thresholds)
9. ORM Usage (SQLAlchemy)
10. Message Queues (Kafka reliable delivery)
