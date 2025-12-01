# User Profile Service

Kafka Consumer and Keycloak ↔ PostgreSQL synchronization service for CityAirQ.

## Role

The User Profile Service acts as:
1. **Kafka Consumer** - Subscribes to `user_topic`
2. **Event Processor** - Applies business logic to user events
3. **Database Synchronizer** - Syncs Keycloak data with PostgreSQL

## Architecture

```
Kafka (user_topic) → User-Profile-Service → Database-Service → PostgreSQL
                           (this service)
```

## Features

- Consumes user events from Kafka topic `user_topic`
- Processes 8 event types: registration, login, logout, role updates, etc.
- Syncs user data between Keycloak and PostgreSQL
- Automatic retries on failures
- Asynchronous processing with asyncio
- Consumer group management for parallel scaling

## Event Types Handled

### USER_REGISTERED
Creates new user in database
- Calls: `POST /users/create` on Database-Service
- Auto-creates user profile (via database trigger)

### USER_LOGIN
Updates last login timestamp
- Calls: `PUT /users/{keycloak_id}/last-login`

### USER_LOGOUT
Logs the logout event
- Currently just logged (can extend in M3)

### ROLE_UPDATED
Updates user role in database
- Calls: `PUT /users/{keycloak_id}/role`
- Validates role is: viewer, editor, or admin

### PROFILE_UPDATED
Updates user profile information
- Currently logged (full implementation in M3)

### PASSWORD_CHANGED
Logs password change event
- Password managed by Keycloak, not stored in PostgreSQL

### EMAIL_VERIFIED
Updates email verification status
- Currently logged (full implementation in M3)

### USER_DEACTIVATED
Soft deletes user
- Currently logged (full implementation in M3)

## Configuration

Environment variables:

```bash
KAFKA_BOOTSTRAP_SERVERS=kafka:29092
KAFKA_USER_TOPIC=user_topic
KAFKA_CONSUMER_GROUP_ID=user-profile-service-group
DATABASE_SERVICE_URL=http://database-service:8002
MAX_RETRIES=3
RETRY_DELAY=5
```

## Running

### With Docker Compose (Recommended)
```bash
docker compose -f deploy/docker-compose.dev.yml up user-profile-service
```

### Standalone (for development)
```bash
cd microservices/user_profile_service
pip install -r requirements.txt
python src/consumer.py
```

## Processing Flow

```
1. Message received from Kafka
   ↓
2. Deserialize JSON message
   ↓
3. Route to event handler based on event_type
   ↓
4. Call Database-Service API
   ↓
5. Commit offset (acknowledge message)
   ↓
6. Wait for next message
```

## Error Handling

- **Processing failure:** Message is NOT committed, will be retried
- **Database Service down:** Retries with exponential backoff
- **Invalid event data:** Logged as error, message committed to avoid blocking
- **Unknown event type:** Logged as warning, message committed

## Consumer Group

- **Group ID:** `user-profile-service-group`
- **Purpose:** Allows horizontal scaling
- **Behavior:** Multiple instances share topic partitions

For M2: Single instance (1 partition)
For M3: Can scale to multiple instances

## Offset Management

- **Auto commit:** Disabled (manual commit after processing)
- **Start position:** `earliest` (process all messages from beginning)
- **Commit strategy:** Per-message after successful processing

## Integration with Database Service

All database operations go through Database-Service REST API:

### Create User
```python
await db_client.create_user(
    keycloak_id="xxx",
    email="user@example.com",
    role="viewer"
)
```

### Update Last Login
```python
await db_client.update_user_last_login("keycloak-id")
```

### Update Role
```python
await db_client.update_user_role("keycloak-id", "editor")
```

## Monitoring

### View Logs
```bash
docker compose -f deploy/docker-compose.dev.yml logs -f user-profile-service
```

### Expected Log Output
```
2025-11-30 22:00:00 - __main__ - INFO - Starting User Profile Service consumer...
2025-11-30 22:00:01 - kafka_client - INFO - Listening for messages on topic 'user_topic'...
2025-11-30 22:00:05 - __main__ - INFO - Received message: offset=0, partition=0, event_type=USER_REGISTERED
2025-11-30 22:00:05 - event_processor - INFO - Processing event: USER_REGISTERED
2025-11-30 22:00:06 - database_client - INFO - User created: keycloak-123
2025-11-30 22:00:06 - __main__ - INFO - Event processed successfully: event-uuid
```

### Consumer Group Status
Check consumer lag (how far behind consumer is):
```bash
docker exec cityairq-kafka kafka-consumer-groups \
  --bootstrap-server localhost:9092 \
  --describe \
  --group user-profile-service-group
```

## Testing

### End-to-End Test

1. **Start services:**
```bash
docker compose -f deploy/docker-compose.dev.yml up -d
```

2. **Publish test event via Gateway:**
```bash
curl -X POST http://localhost:8001/events/simulate/user-registered \
  -H "Content-Type: application/json" \
  -d '{
    "keycloak_id": "test-123",
    "email": "test@cityairq.com",
    "role": "viewer"
  }'
```

3. **Check User-Profile-Service logs:**
```bash
docker compose -f deploy/docker-compose.dev.yml logs user-profile-service | tail -20
```

Expected output:
```
user-profile-service | INFO - Received message: event_type=USER_REGISTERED
user-profile-service | INFO - User created: test-123
user-profile-service | INFO - Event processed successfully
```

4. **Verify in database:**
```bash
curl http://localhost:8002/users/keycloak/test-123
```

Should return the created user.

## Troubleshooting

**Consumer not starting:**
- Check if Kafka is running: `docker compose logs kafka`
- Verify Kafka topic exists: 
  ```bash
  docker exec cityairq-kafka kafka-topics --list --bootstrap-server localhost:9092
  ```

**Messages not being processed:**
- Check consumer logs for errors
- Verify Database-Service is healthy: `curl http://localhost:8002/health`
- Check consumer group status (see Monitoring section)

**Database operations failing:**
- Ensure PostgreSQL is running: `docker compose logs postgres`
- Check Database-Service logs: `docker compose logs database-service`
- Verify network connectivity between services

**Consumer lag increasing:**
- Processing is slower than message arrival rate
- Consider scaling to multiple instances (M3)
- Check for slow Database-Service responses

## Dependencies

- kafka-python - Kafka consumer
- httpx - Async HTTP client for Database-Service
- pydantic - Data validation
- python-dotenv - Environment configuration

## Performance Notes

- Processes messages sequentially (one at a time)
- Each message fully processed before next
- Async I/O for Database-Service calls
- Max 10 messages polled per batch

## Scaling (M3)

To run multiple instances:

```bash
docker compose -f deploy/docker-compose.dev.yml up --scale user-profile-service=3
```

Requirements:
- Increase topic partitions to 3+
- Same consumer group ID across instances
- Load balancer (not needed for Kafka consumers)
