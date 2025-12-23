# CityAirQ - Distributed Air Quality Monitoring System

Real-time air quality monitoring platform with microservices architecture, featuring SSO authentication, event-driven messaging, Redis caching, and time-series data storage for air pollution tracking in Bucharest.

![Architecture Diagram](<docs/SCD Design.png>)

## Quick Start

### Prerequisites

- Docker 24.0+ with Docker Compose 2.20+
- 8GB RAM available
- Free ports: 3000, 8001-8004, 8080, 5432, 6379, 9000, 9092, 2181, 8812

### Run with Docker Compose (Development)

```bash
# Make scripts executable
chmod +x scripts/*.sh

# Start all services
./scripts/run.sh

# Run system tests
./scripts/test.sh
```

### Run with Docker Swarm (Production)

```bash
# Deploy stack (12 services)
./swarm/swarm-deploy.sh

# Check status
./swarm/swarm-status.sh

# Scale services
docker service scale cityairq_gateway=10
docker service scale cityairq_data-provider-service=5
```

## Access Points

| Service | URL | Credentials | Purpose |
|---------|-----|-------------|---------|
| **React Client** | http://localhost:3000 | admin@cityairq.com / test123 | Web UI |
| **Keycloak Admin** | http://localhost:8080 | admin / admin | SSO Management |
| **Gateway API** | http://localhost:8001/docs | JWT Required | API Gateway |
| **Database API** | http://localhost:8002/docs | - | User CRUD + Cache |
| **Ingest API** | http://localhost:8003/docs | - | Sensor Data Ingestion |
| **Data Provider API** | http://localhost:8004/docs | - | Air Quality Queries |
| **QuestDB Console** | http://localhost:9000 | admin / quest | Time-Series DB |
| **PostgreSQL** | localhost:5432 | cityairq_user / cityairq_password_2025 | User Database |
| **Redis** | localhost:6379 | redis_password_2025 | Cache Layer |
| **Kafka** | localhost:9092 | - | Message Broker |

## Architecture

### System Components (12 Services)

#### Frontend Layer
1. **React Client** - TypeScript web application with Tailwind CSS

#### API Layer
2. **Gateway Service** - API Gateway + JWT authentication + Kafka producer
3. **Database Service** - User CRUD with Redis caching (40x speedup)
4. **Ingest Service** - Air quality validation (WHO thresholds) + Kafka publisher
5. **Data Provider Service** - QuestDB queries + Kafka consumer

#### Background Workers
6. **User Profile Service** - Kafka consumer for user event processing

#### Infrastructure
7. **Keycloak** - SSO authentication (OAuth 2.0 / OpenID Connect)
8. **PostgreSQL 16** - User data with SQLAlchemy ORM
9. **QuestDB** - Time-series database for sensor readings
10. **Redis 7** - Caching layer with LRU eviction
11. **Apache Kafka 3.5** - Event streaming platform
12. **Zookeeper** - Kafka coordination service

### Data Flows

#### User Management Flow
```
React Client → Gateway (JWT) → Keycloak (SSO)
              ↓
           Kafka (user_topic)
              ↓
    User Profile Service → Database Service → PostgreSQL
                                   ↓
                              Redis Cache
```

#### Air Quality Pipeline
```
Sensor → Ingest Service (WHO validation) → Kafka (sensor_data_topic)
                                               ↓
                                      Data Provider Service
                                               ↓
                                          QuestDB (time-series)
                                               ↓
                                    React Client (queries)
```

### Communication Patterns

- **Synchronous**: HTTP REST between services
- **Asynchronous**: Kafka for event-driven communication
- **Caching**: Redis for GET requests (5-minute TTL)
- **Authentication**: JWT tokens validated against Keycloak

## Tech Stack

### Backend Services
- **Python 3.11** - All microservices
- **FastAPI 0.109** - REST API framework
- **SQLAlchemy 2.0** - PostgreSQL ORM
- **Pydantic 2.5** - Data validation
- **kafka-python 2.0** - Kafka client
- **redis-py 5.0** - Redis client
- **psycopg2 2.9** - PostgreSQL driver for QuestDB

### Frontend
- **React 18** with TypeScript
- **Vite 5** - Build tool
- **Tailwind CSS** - Utility-first styling
- **Axios** - HTTP client
- **React Router** - Navigation

### Databases
- **PostgreSQL 16-alpine** - User data
- **QuestDB 7.3** - Time-series data (100K rows/sec)
- **Redis 7-alpine** - Cache layer

### Messaging & Auth
- **Apache Kafka 3.5** (Confluent Platform) - Event streaming
- **Zookeeper 3.5** - Kafka coordination
- **Keycloak 23** - SSO platform

### Infrastructure
- **Docker 24+** - Containerization
- **Docker Swarm** - Orchestration
- **Nginx 1.25** - Frontend reverse proxy

## Project Structure

```
city_air_quality_with_users/
├── client/                          # React TypeScript frontend
│   ├── src/
│   ├── Dockerfile
│   └── package.json
├── microservices/
│   ├── client_message_handler/      # Gateway (8001)
│   │   ├── src/gateway.py
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   ├── database_service/            # Database API (8002)
│   │   ├── src/
│   │   │   ├── database_service.py
│   │   │   ├── postgres_client.py
│   │   │   └── cache.py
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   ├── user_profile_service/        # Kafka consumer
│   │   ├── src/
│   │   │   ├── consumer.py
│   │   │   └── event_processor.py
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   ├── ingest_service/              # Ingest API (8003) [M3]
│   │   ├── src/ingest_service.py
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   └── data_provider_service/       # Data Provider API (8004) [M3]
│       ├── src/
│       │   ├── data_provider.py
│       │   └── questdb_client.py
│       ├── Dockerfile
│       └── requirements.txt
├── common/                          # Shared Kafka library
│   └── kafka_client.py
├── config/
│   ├── keycloak/realm-export.json  # SSO configuration
│   ├── postgres/init-db.sql        # Database schema
│   ├── questdb/README.md           # QuestDB docs [M3]
│   └── redis/redis.conf            # Cache configuration
├── deploy/
│   ├── docker-compose.dev.yml      # Compose (12 services)
│   └── docker-stack.yml            # Swarm (12 services)
├── swarm/
│   ├── swarm-init.sh
│   ├── swarm-deploy.sh
│   ├── swarm-status.sh
│   └── swarm-stop.sh
├── scripts/
│   ├── run.sh                      # Start all services
│   ├── stop.sh                     # Stop all services
│   ├── clean.sh                    # Remove containers/volumes
│   └── test.sh                     # Run 47 system tests
└── .env                            # Environment variables
```

## Testing

### Automated System Tests

```bash
./scripts/test.sh
```

**47 tests covering:**
1. Keycloak SSO (JWT authentication)
2. PostgreSQL (user database)
3. Database Service (REST API + caching)
4. Kafka (message broker, topics, consumer groups)
5. Redis (caching layer, performance)
6. Gateway (API Gateway + event publishing)
7. User Profile Service (Kafka consumer)
8. Ingest Service (WHO validation)
9. QuestDB (time-series database)
10. Data Provider (queries + aggregations)
11. Redis Caching Performance (40x speedup)
12. End-to-End Air Quality Flow

### Manual Testing Examples

#### Test User Management Flow
```bash
# 1. Get JWT token
TOKEN=$(curl -s -X POST http://localhost:8080/realms/cityairq/protocol/openid-connect/token \
  -d "client_id=cityairq-client" \
  -d "username=admin@cityairq.com" \
  -d "password=test123" \
  -d "grant_type=password" | jq -r '.access_token')

# 2. Publish USER_REGISTERED event
curl -X POST http://localhost:8001/events/simulate/user-registered \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "keycloak_id": "test-user-001",
    "email": "test@cityairq.com",
    "username": "testuser",
    "first_name": "Test",
    "last_name": "User",
    "role": "viewer"
  }'

# 3. Verify user created (wait 3 seconds)
sleep 3
curl http://localhost:8002/users/keycloak/test-user-001
```

#### Test Air Quality Pipeline
```bash
# 1. Submit sensor reading
curl -X POST http://localhost:8003/readings \
  -H "Content-Type: application/json" \
  -d '{
    "sensor_id": "bucuresti-victoriei-001",
    "location_lat": 44.4268,
    "location_lon": 26.1025,
    "pm10": 45.2,
    "pm25": 22.1,
    "no2": 38.5
  }'

# 2. Query latest readings (wait 5 seconds)
sleep 5
curl "http://localhost:8004/readings/latest?limit=10"

# 3. Get sensor statistics
curl "http://localhost:8004/readings/statistics?sensor_id=bucuresti-victoriei-001&period=day"

# 4. List all sensors
curl http://localhost:8004/sensors
```

#### Test Redis Caching
```bash
# 1. Clear cache
docker exec cityairq-redis redis-cli -a redis_password_2025 FLUSHDB

# 2. First request (cache MISS - slow)
time curl http://localhost:8002/users

# 3. Second request (cache HIT - fast)
time curl http://localhost:8002/users

# 4. Check cache keys
docker exec cityairq-redis redis-cli -a redis_password_2025 KEYS "*"
```

## Configuration

### Environment Variables (.env)

```bash
# PostgreSQL
POSTGRES_DB=cityairq
POSTGRES_USER=cityairq_user
POSTGRES_PASSWORD=cityairq_password_2025
POSTGRES_HOST=postgres
POSTGRES_PORT=5432

# Redis
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_PASSWORD=redis_password_2025
REDIS_MAX_MEMORY=256mb
REDIS_EVICTION_POLICY=allkeys-lru

# Kafka
KAFKA_BOOTSTRAP_SERVERS=kafka:29092
KAFKA_USER_TOPIC=user_topic
KAFKA_SENSOR_TOPIC=sensor_data_topic
KAFKA_CONSUMER_GROUP=user-profile-service-group
KAFKA_DATA_PROVIDER_GROUP=data-provider-group

# QuestDB [M3]
QUESTDB_HOST=questdb
QUESTDB_PORT=8812
QUESTDB_HTTP_PORT=9000

# Keycloak
KEYCLOAK_REALM=cityairq
KEYCLOAK_CLIENT_ID=cityairq-client
KEYCLOAK_SERVER_URL=http://keycloak:8080

# Service Ports
GATEWAY_PORT=8001
DATABASE_SERVICE_PORT=8002
INGEST_SERVICE_PORT=8003
DATA_PROVIDER_PORT=8004
REACT_CLIENT_PORT=3000
```

### Service Port Mapping

| Port | Service | Purpose |
|------|---------|---------|
| 3000 | React Client | Frontend UI |
| 8001 | Gateway | API Gateway + JWT |
| 8002 | Database Service | User CRUD + Cache |
| 8003 | Ingest Service | Sensor data validation [M3] |
| 8004 | Data Provider | Air quality queries [M3] |
| 8080 | Keycloak | SSO authentication |
| 5432 | PostgreSQL | User database |
| 6379 | Redis | Cache layer |
| 9000 | QuestDB Console | Time-series UI [M3] |
| 8812 | QuestDB PostgreSQL | PostgreSQL wire protocol [M3] |
| 9009 | QuestDB InfluxDB | InfluxDB line protocol [M3] |
| 9092 | Kafka | Message broker |
| 2181 | Zookeeper | Kafka coordination |

## Development

### Local Development Setup

```bash
# Python services (example: Gateway)
cd microservices/client_message_handler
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
# Access PostgreSQL
docker exec -it cityairq-postgres psql -U cityairq_user -d cityairq

# Run migrations
docker exec -i cityairq-postgres psql -U cityairq_user -d cityairq < config/postgres/init-db.sql

# View users
docker exec cityairq-postgres psql -U cityairq_user -d cityairq -c "SELECT id, email, role FROM users;"
```

### QuestDB Management

```bash
# Access QuestDB Console
open http://localhost:9000

# Query via PostgreSQL protocol
docker exec -it cityairq-questdb psql -h localhost -p 8812 -U admin -d qdb

# Sample queries
SELECT * FROM air_quality_readings ORDER BY timestamp DESC LIMIT 10;
SELECT sensor_id, COUNT(*) as readings FROM air_quality_readings GROUP BY sensor_id;
SELECT AVG(pm10), AVG(pm25) FROM air_quality_readings WHERE timestamp > now() - 1h;
```

### Kafka Management

```bash
# List topics
docker exec cityairq-kafka kafka-topics --list --bootstrap-server localhost:9092

# Describe topic
docker exec cityairq-kafka kafka-topics --describe --topic user_topic --bootstrap-server localhost:9092

# Consumer group status
docker exec cityairq-kafka kafka-consumer-groups --describe --group user-profile-service-group --bootstrap-server localhost:9092

# Read messages
docker exec cityairq-kafka kafka-console-consumer --bootstrap-server localhost:9092 --topic user_topic --from-beginning
```

### Redis Management

```bash
# Connect to Redis
docker exec -it cityairq-redis redis-cli -a redis_password_2025

# View all keys
KEYS *

# Get cached value
GET users:all

# Clear all cache
FLUSHDB

# Monitor commands
MONITOR
```

## Monitoring & Logging

### View Logs

```bash
# All services
docker compose -f deploy/docker-compose.dev.yml logs -f

# Specific service
docker logs -f cityairq-gateway
docker logs -f cityairq-ingest-service
docker logs -f cityairq-data-provider-service

# Swarm service logs
docker service logs -f cityairq_gateway
docker service logs -f cityairq_data-provider-service
```

### Health Checks

All services expose `/health` endpoints:

```bash
curl http://localhost:8001/health  # Gateway
curl http://localhost:8002/health  # Database Service
curl http://localhost:8003/health  # Ingest Service
curl http://localhost:8004/health  # Data Provider
curl http://localhost:3000/health  # React Client
```

### Performance Monitoring

```bash
# Kafka consumer lag
docker exec cityairq-kafka kafka-consumer-groups --describe --group data-provider-group --bootstrap-server localhost:9092

# Redis memory usage
docker exec cityairq-redis redis-cli -a redis_password_2025 INFO memory

# QuestDB metrics
curl http://localhost:9000/metrics

# Container stats
docker stats cityairq-gateway cityairq-database-service cityairq-ingest-service
```

## Scaling & Production

### Docker Swarm Scaling

```bash
# Scale Gateway (API load)
docker service scale cityairq_gateway=10

# Scale Database Service (read queries)
docker service scale cityairq_database-service=5

# Scale Data Provider (Kafka consumers)
docker service scale cityairq_data-provider-service=3

# Scale User Profile Service
docker service scale cityairq_user-profile-service=3

# Check replica status
docker service ps cityairq_gateway
```

### Resource Limits (docker-stack.yml)

```yaml
services:
  gateway:
    deploy:
      replicas: 10
      resources:
        limits:
          cpus: '0.5'
          memory: 512M
        reservations:
          cpus: '0.25'
          memory: 256M
```

### Load Balancing

Docker Swarm automatically load balances across replicas:
- Round-robin DNS for service discovery
- Ingress network for external traffic
- Overlay network for inter-service communication

## Security

### Production Checklist

Before deploying to production:

- [ ] Change all default passwords in `.env`
- [ ] Enable HTTPS with valid SSL certificates (Nginx + Let's Encrypt)
- [ ] Configure firewall rules (UFW / iptables)
- [ ] Enable Keycloak production mode with PostgreSQL
- [ ] Use Docker secrets for sensitive data
- [ ] Enable authentication for Redis (`requirepass`)
- [ ] Enable authentication for Kafka (SASL/SCRAM)
- [ ] Configure rate limiting on Gateway (e.g., 100 req/min per IP)
- [ ] Enable CORS restrictions in all services
- [ ] Set up log aggregation (ELK stack / Grafana Loki)
- [ ] Configure backup strategy for PostgreSQL and QuestDB
- [ ] Enable monitoring (Prometheus + Grafana)

### Current Development Credentials

**These are for development only and MUST be changed in production:**

| Service | Username | Password | Purpose |
|---------|----------|----------|---------|
| Keycloak Admin | admin | admin | SSO management |
| PostgreSQL | cityairq_user | cityairq_password_2025 | User database |
| QuestDB | admin | quest | Time-series database |
| Redis | - | redis_password_2025 | Cache authentication |
| React Test User | admin@cityairq.com | test123 | Demo login |

## Troubleshooting

### Services Not Starting

```bash
# Check container status
docker ps -a

# View logs
docker compose -f deploy/docker-compose.dev.yml logs

# Reset everything
./scripts/clean.sh
./scripts/run.sh
```

### Port Conflicts

```bash
# Find process using port
sudo lsof -i :3000
sudo netstat -tulpn | grep :8001

# Kill process
kill -9 <PID>
```

### Database Connection Issues

```bash
# PostgreSQL health
docker exec cityairq-postgres pg_isready -U cityairq_user

# Check database
docker exec cityairq-postgres psql -U cityairq_user -l

# QuestDB health [M3]
curl http://localhost:9000/
docker logs cityairq-questdb
```

### Kafka Issues

```bash
# Verify Kafka broker
docker exec cityairq-kafka kafka-broker-api-versions --bootstrap-server localhost:9092

# Check consumer lag
docker exec cityairq-kafka kafka-consumer-groups --describe --group data-provider-group --bootstrap-server localhost:9092

# Reset consumer offsets (development only!)
docker exec cityairq-kafka kafka-consumer-groups --reset-offsets --to-earliest --execute --group data-provider-group --topic sensor_data_topic --bootstrap-server localhost:9092
```

### Redis Cache Not Working

```bash
# Test Redis connectivity
docker exec cityairq-redis redis-cli -a redis_password_2025 PING

# Check cache keys
docker exec cityairq-redis redis-cli -a redis_password_2025 KEYS "*"

# Monitor cache operations
docker exec cityairq-redis redis-cli -a redis_password_2025 MONITOR

# Clear cache and retry
docker exec cityairq-redis redis-cli -a redis_password_2025 FLUSHDB
```

### QuestDB Issues

```bash
# Check QuestDB logs
docker logs cityairq-questdb

# Verify table exists
curl http://localhost:9000 -d "SELECT * FROM air_quality_readings LIMIT 1"

# Check data insertion
docker logs cityairq-data-provider-service | grep "Inserted reading"
```

## Documentation

### API Documentation

- Gateway: http://localhost:8001/docs
- Database Service: http://localhost:8002/docs
- Ingest Service: http://localhost:8003/docs
- Data Provider: http://localhost:8004/docs

### Configuration Files

- Keycloak Realm: `config/keycloak/realm-export.json`
- PostgreSQL Schema: `config/postgres/init-db.sql`
- Redis Config: `config/redis/redis.conf`
- Compose Services: `deploy/docker-compose.dev.yml`
- Swarm Stack: `deploy/docker-stack.yml`

### Architecture Documentation

See `/docs` folder for:
- System design diagrams
- Data flow diagrams
- Sequence diagrams
- Component interaction diagrams

## Educational Context

This project demonstrates:

1. **Microservices Architecture**: 12 independent services
2. **Event-Driven Design**: Kafka for asynchronous communication
3. **Caching Strategies**: Redis for performance optimization
4. **Time-Series Data**: QuestDB for sensor readings
5. **SSO Integration**: Keycloak for authentication
6. **Container Orchestration**: Docker Swarm for scaling
7. **REST API Design**: FastAPI with OpenAPI documentation
8. **Data Validation**: Pydantic models with WHO thresholds
9. **ORM Usage**: SQLAlchemy for database abstraction
10. **Message Queues**: Kafka for reliable event delivery
