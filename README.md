# CityAirQ - Distributed Air Quality Monitoring System

Real-time air quality monitoring platform built with microservices architecture, featuring user authentication, message queuing, and distributed deployment.

![alt text](<docs/SCD Design.png>)

## Quick Start

### Prerequisites

- Docker 24.0+
- Docker Compose 2.20+
- 8GB RAM available
- Ports free: 3000, 8080, 8001, 8002, 5432, 6379, 9092, 2181

### Run with Docker Compose

```bash
# Make scripts executable
chmod +x scripts/*.sh

# Start all services
./scripts/start.sh

# Wait 30-90 seconds for initialization
```

### Run with Docker Swarm

```bash
# Initialize swarm
./swarm/swarm-init.sh

# Deploy stack
./swarm/swarm-deploy.sh

# Check status
./swarm/swarm-status.sh
```

### Access Points

| Service | URL | Credentials |
|---------|-----|-------------|
| React Client | http://localhost:3000 | admin@cityairq.com / test123 |
| Keycloak Admin | http://localhost:8080 | admin / admin |
| Gateway API | http://localhost:8001/docs | - |
| Database API | http://localhost:8002/docs | - |
| PostgreSQL | localhost:5432 | cityairq_user / cityairq_password_2025 |
| Redis | localhost:6379 | redis_password_2025 |
| Kafka | localhost:9092 | - |

## Architecture

### System Components

1. **Frontend** - React TypeScript web application
2. **Gateway** - API gateway with Kafka producer
3. **User Profile Service** - Kafka consumer for user synchronization
4. **Database Service** - Centralized database access layer
5. **Keycloak** - SSO authentication and authorization
6. **PostgreSQL** - User and profile data storage
7. **Kafka** - Message queue for event-driven architecture
8. **Redis** - Caching layer
9. **Docker Swarm** - Container orchestration

### Data Flow

```
React Client → Gateway → Kafka → User Profile Service → Database Service → PostgreSQL
              ↓                                                    ↓
           Keycloak                                             Redis Cache
```

### Component Communication

- **Client ↔ Gateway**: HTTPS REST API
- **Gateway ↔ Keycloak**: JWT validation
- **Gateway → Kafka**: Event publishing
- **Kafka → User Profile Service**: Event consumption
- **User Profile Service → Database Service**: HTTP REST
- **Database Service → PostgreSQL**: SQL connections

## Tech Stack

### Backend
- Python 3.11
- FastAPI - REST API framework
- SQLAlchemy - ORM for PostgreSQL
- kafka-python - Message queue client
- Pydantic - Data validation

### Frontend
- React 18 with TypeScript
- Vite - Build tool
- Tailwind CSS - Styling
- Axios - HTTP client

### Infrastructure
- Docker & Docker Compose
- Docker Swarm - Orchestration
- Nginx - Frontend server
- PostgreSQL 16 - Relational database
- Redis 7 - Cache
- Apache Kafka 3.5 - Message broker
- Keycloak 23 - Identity management

## Scripts

### Development (Docker Compose)

```bash
./scripts/start.sh   # Start all services
./scripts/stop.sh    # Stop all services
./scripts/reset.sh   # Remove all data and volumes
./scripts/test.sh    # Run system tests
```

### Production (Docker Swarm)

```bash
./swarm/swarm-init.sh    # Initialize swarm cluster
./swarm/swarm-deploy.sh  # Deploy production stack
./swarm/swarm-status.sh  # Check deployment status
./swarm/swarm-stop.sh    # Remove stack
```

## Testing

Run comprehensive system tests:

```bash
./scripts/test.sh
```

Tests cover:
- Keycloak authentication (JWT tokens)
- PostgreSQL database connectivity
- Database Service REST endpoints
- Kafka message queue
- Redis caching
- Gateway API and event publishing
- User Profile Service message consumption
- React Client frontend
- Docker Swarm orchestration

## Project Structure

```
city_air_quality_with_users/
├── client/                      # React TypeScript frontend
├── microservices/
│   ├── gateway/                 # API Gateway + Kafka producer
│   ├── user_profile_service/    # Kafka consumer + processor
│   └── database_service/        # Database access layer
├── common/                      # Shared Kafka library
├── config/
│   ├── keycloak/               # SSO configuration
│   ├── postgres/               # Database schema
│   └── redis/                  # Cache configuration
├── deploy/
│   ├── docker-compose.dev.yml  # Compose configuration
│   └── docker-stack.yml        # Swarm stack definition
├── swarm/
│   └── *.sh                    # Swarm management scripts
└── scripts/
    └── *.sh                    # Development scripts
```

## Configuration

### Environment Variables

Key variables in `.env`:

```bash
# PostgreSQL
POSTGRES_DB=cityairq
POSTGRES_USER=cityairq_user
POSTGRES_PASSWORD=cityairq_password_2025

# Kafka
KAFKA_BOOTSTRAP_SERVERS=kafka:29092
KAFKA_USER_TOPIC=user_topic

# Redis
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_PASSWORD=redis_password_2025

# Keycloak
KEYCLOAK_REALM=cityairq
```

### Service Ports

- 3000: React Client
- 8001: Gateway Service
- 8002: Database Service
- 8080: Keycloak
- 5432: PostgreSQL
- 6379: Redis
- 9092: Kafka
- 2181: Zookeeper

## Development

### Prerequisites for Local Development

```bash
# Python services
cd microservices/gateway
pip install -r requirements.txt
python src/gateway.py

# React client
cd client
npm install
npm run dev
```

### Database Migrations

```bash
# Access PostgreSQL
docker exec -it cityairq-postgres psql -U cityairq_user -d cityairq

# Run SQL scripts
docker exec -i cityairq-postgres psql -U cityairq_user -d cityairq < config/postgres/init-db.sql
```

### Kafka Topic Management

```bash
# List topics
docker exec cityairq-kafka kafka-topics --list --bootstrap-server localhost:9092

# Describe topic
docker exec cityairq-kafka kafka-topics --describe --topic user_topic --bootstrap-server localhost:9092

# Consumer group status
docker exec cityairq-kafka kafka-consumer-groups --describe --group user-profile-service-group --bootstrap-server localhost:9092
```

## Monitoring

### View Logs

```bash
# All services
docker compose -f deploy/docker-compose.dev.yml logs -f

# Specific service
docker compose -f deploy/docker-compose.dev.yml logs -f gateway

# Swarm service logs
docker service logs cityairq_gateway -f
```

### Health Checks

```bash
curl http://localhost:8001/health  # Gateway
curl http://localhost:8002/health  # Database Service
curl http://localhost:3000/health  # React Client
```

## Scaling

### Docker Swarm Scaling

```bash
# Scale gateway to 10 replicas
docker service scale cityairq_gateway=10

# Scale database service to 5 replicas
docker service scale cityairq_database-service=5

# Scale user profile service for parallel consumption
docker service scale cityairq_user-profile-service=5
```

## Troubleshooting

### Services not starting

```bash
# Check container status
docker ps -a

# View logs
docker compose -f deploy/docker-compose.dev.yml logs

# Reset everything
./scripts/reset.sh
./scripts/start.sh
```

### Port conflicts

```bash
# Find process using port
sudo lsof -i :3000

# Kill process
kill -9 <PID>
```

### Database connection issues

```bash
# Verify PostgreSQL is running
docker exec cityairq-postgres pg_isready -U cityairq_user

# Check database exists
docker exec cityairq-postgres psql -U cityairq_user -l
```

### Kafka issues

```bash
# Verify Kafka is accessible
docker exec cityairq-kafka kafka-broker-api-versions --bootstrap-server localhost:9092

# Check consumer lag
docker exec cityairq-kafka kafka-consumer-groups --describe --group user-profile-service-group --bootstrap-server localhost:9092
```

## Security Notes

### Production Deployment

Before deploying to production:

1. Change all default passwords in `.env`
2. Enable HTTPS with valid SSL certificates
3. Configure firewall rules
4. Enable Keycloak production mode
5. Use Docker secrets for sensitive data
6. Enable authentication for Redis and Kafka
7. Configure rate limiting on Gateway

### Current Development Credentials

These are for development only and should be changed:

- Keycloak Admin: admin / admin
- PostgreSQL: cityairq_user / cityairq_password_2025
- Redis: redis_password_2025
- React Test User: admin@cityairq.com / test123

## License

MIT License - See LICENSE file for details

## Contributing

This is an educational project. For contributions or questions, please open an issue.
