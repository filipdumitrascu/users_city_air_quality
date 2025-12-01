# Client Message Handler (Gateway Service)

API Gateway and Kafka Producer for CityAirQ.

## Role

The Gateway Service acts as:
1. **API Gateway** - Entry point for client requests
2. **Kafka Producer** - Publishes user events to `user_topic`
3. **Event Simulator** - For M2 testing (simulates Keycloak webhooks)

## Architecture

```
React Client → Gateway (this service) → Kafka → User-Profile-Service
                                      ↓
                                  user_topic
```

## Features

- Publishes user events to Kafka topic `user_topic`
- Simulates Keycloak events for M2 testing
- REST API endpoints for event triggering
- Health check endpoint
- Auto-generated API documentation (Swagger/ReDoc)

## API Endpoints

### Root
- `GET /` - Service information

### Health
- `GET /health` - Health check

### Events (M2 Testing - Simulate Keycloak Events)
- `POST /events/simulate/user-registered` - Simulate user registration
- `POST /events/simulate/user-login` - Simulate user login
- `POST /events/simulate/user-logout` - Simulate user logout
- `POST /events/simulate/role-updated` - Simulate role change
- `POST /events/simulate/profile-updated` - Simulate profile update

### Documentation
- `GET /docs` - Interactive API documentation (Swagger UI)
- `GET /redoc` - Alternative API documentation (ReDoc)

## Configuration

Environment variables:

```bash
SERVICE_PORT=8001
KAFKA_BOOTSTRAP_SERVERS=kafka:29092
KAFKA_USER_TOPIC=user_topic
KEYCLOAK_URL=http://keycloak:8080
DATABASE_SERVICE_URL=http://database-service:8002
```

## Running Locally

### With Docker Compose (Recommended)
```bash
docker compose -f deploy/docker-compose.dev.yml up gateway
```

### Standalone (for development)
```bash
cd microservices/client_message_handler
pip install -r requirements.txt
python src/gateway.py
```

## Testing

### Simulate User Registration
```bash
curl -X POST http://localhost:8001/events/simulate/user-registered \
  -H "Content-Type: application/json" \
  -d '{
    "keycloak_id": "test-user-123",
    "email": "testuser@cityairq.com",
    "username": "testuser",
    "first_name": "Test",
    "last_name": "User",
    "role": "viewer",
    "email_verified": true
  }'
```

Expected response:
```json
{
  "status": "accepted",
  "message": "USER_REGISTERED event published to Kafka",
  "event_id": "550e8400-e29b-41d4-a716-446655440000",
  "keycloak_id": "test-user-123"
}
```

### Simulate User Login
```bash
curl -X POST http://localhost:8001/events/simulate/user-login \
  -H "Content-Type: application/json" \
  -d '{
    "keycloak_id": "test-user-123"
  }'
```

### Simulate Role Update
```bash
curl -X POST http://localhost:8001/events/simulate/role-updated \
  -H "Content-Type: application/json" \
  -d '{
    "keycloak_id": "test-user-123",
    "new_role": "editor"
  }'
```

### Check Health
```bash
curl http://localhost:8001/health
```

## Event Message Format

All events published to Kafka follow this schema (from `common/message_schemas.py`):

```json
{
  "event_type": "USER_REGISTERED",
  "event_id": "uuid-here",
  "timestamp": "2025-11-30T22:00:00Z",
  "keycloak_id": "keycloak-user-id",
  "email": "user@example.com",
  "username": "username",
  "first_name": "John",
  "last_name": "Doe",
  "role": "viewer",
  "email_verified": true,
  "ip_address": "192.168.1.1",
  "user_agent": "Mozilla/5.0...",
  "metadata": {}
}
```

## Integration with Other Services

### Kafka
- **Topic:** `user_topic`
- **Bootstrap servers:** `kafka:29092` (Docker network)
- **Message format:** JSON (see `common/message_schemas.py`)

### User-Profile-Service
- Gateway publishes → User-Profile-Service consumes
- No direct communication between services

### Database-Service
- No direct communication in M2
- In M3: Gateway will query Database-Service for user data

## M2 vs M3 Differences

**M2 (Current):**
- Simulated Keycloak events via `/events/simulate/*` endpoints
- Manual testing through API calls

**M3 (Future):**
- Real Keycloak webhook integration
- JWT validation for client requests
- Authentication endpoints (`/auth/login`, `/auth/register`)
- Direct Keycloak API calls

## Troubleshooting

**Gateway won't start:**
- Check if Kafka is running: `docker compose -f deploy/docker-compose.dev.yml logs kafka`
- Verify port 8001 is free: `sudo lsof -i :8001`

**Events not being published:**
- Check Kafka connection: `curl http://localhost:8001/health`
- View logs: `docker compose -f deploy/docker-compose.dev.yml logs gateway`

**Cannot simulate events:**
- Ensure request payload is valid JSON
- Check API documentation: `http://localhost:8001/docs`

## Dependencies

- FastAPI - Web framework
- kafka-python - Kafka client
- Pydantic - Data validation
- httpx - HTTP client (for M3 Keycloak integration)
- python-jose - JWT validation (for M3)

## Logs

View real-time logs:
```bash
docker compose -f deploy/docker-compose.dev.yml logs -f gateway
```

## Performance Notes

- Producer configured with `acks='all'` for reliability
- Messages compressed with gzip
- Max 1 in-flight request for ordering guarantee
