# User Profile Service

Kafka consumer that synchronizes user events from Keycloak to PostgreSQL database.

## Purpose

User Profile Service:
- Consumes user events from Kafka topic
- Processes events based on type (register, login, update, etc.)
- Synchronizes data with PostgreSQL via Database Service
- Maintains user profiles and activity logs

## Architecture

```
Kafka (user_topic) → User Profile Service → Database Service → PostgreSQL
```

The service runs continuously, listening for messages on the Kafka topic and processing them asynchronously.

## Event Processing

### Supported Events

**USER_REGISTERED** - Creates new user
- Calls Database Service POST /users
- Creates user profile automatically (via trigger)
- Logs registration activity

**USER_LOGIN** - Updates last login timestamp
- Calls Database Service PUT /users/{id}/last-login
- Logs login activity with IP and user agent

**USER_LOGOUT** - Records logout activity
- Logs logout event
- Future: Session cleanup

**ROLE_UPDATED** - Changes user role
- Calls Database Service PUT /users/{id}/role
- Validates role (viewer, editor, admin)
- Logs role change activity

**PROFILE_UPDATED** - Updates user profile
- Calls Database Service PUT /users/{id}
- Updates email, names, verification status
- Logs profile update activity

**PASSWORD_CHANGED** - Records password change
- Logs password change activity
- Future: Send notification email

**EMAIL_VERIFIED** - Marks email as verified
- Calls Database Service PUT /users/{id}
- Sets email_verified = true
- Logs verification activity

**USER_DEACTIVATED** - Deactivates user account
- Calls Database Service PUT /users/{id}
- Sets active = false
- Logs deactivation activity

## Commands

### Run Locally

```bash
cd microservices/user_profile_service

# Install dependencies
pip install -r requirements.txt

# Start consumer
python src/consumer.py
```

### Run with Docker

```bash
# Build image
docker build -t cityairq-user-profile-service:latest .

# Run container
docker run \
  -e KAFKA_BOOTSTRAP_SERVERS=kafka:29092 \
  -e DATABASE_SERVICE_URL=http://database-service:8002 \
  cityairq-user-profile-service:latest
```

### Monitor Processing

```bash
# View logs (Docker Compose)
docker compose -f deploy/docker-compose.dev.yml logs user-profile-service -f

# View logs (Docker Swarm)
docker service logs cityairq_user-profile-service -f

# Check consumer group lag
docker exec cityairq-kafka kafka-consumer-groups \
  --describe \
  --group user-profile-service-group \
  --bootstrap-server localhost:9092
```

## Configuration

### Environment Variables

```bash
LOG_LEVEL=INFO
ENVIRONMENT=development

# Kafka
KAFKA_BOOTSTRAP_SERVERS=kafka:29092
KAFKA_USER_TOPIC=user_topic
KAFKA_CONSUMER_GROUP=user-profile-service-group

# Database Service
DATABASE_SERVICE_URL=http://database-service:8002
```

### Kafka Consumer Settings

- Consumer Group: user-profile-service-group
- Auto Offset Reset: earliest (process from beginning)
- Max Poll Records: 10 (batch size)
- Manual Commit: Only after successful processing
- Enable Auto Commit: False (manual control)

## Processing Flow

### Event Lifecycle

1. **Receive** - Consumer polls Kafka topic
2. **Deserialize** - Parse JSON to UserEventMessage
3. **Validate** - Check required fields
4. **Route** - Dispatch to appropriate handler
5. **Process** - Call Database Service API
6. **Log** - Record activity
7. **Commit** - Mark message as processed

### Error Handling

- **Validation Error** - Log and skip message
- **Database Error** - Log, do NOT commit (retry)
- **Network Error** - Log, do NOT commit (retry)
- **Unknown Error** - Log, do NOT commit (retry)

Failed messages will be retried on next poll.

## Integration

### Kafka Topic

Subscribes to: `user_topic`

### Database Service API

Calls these endpoints:
- POST /users - Create user
- PUT /users/{id}/last-login - Update login
- PUT /users/{id}/role - Update role
- PUT /users/{id} - Update profile
- GET /users/keycloak/{id} - Get user by Keycloak ID
- POST /users/{id}/activities - Log activity

### Common Library

Uses shared code from `common/`:
- KafkaSubscriber for message consumption
- UserEventMessage for data validation
- EventType enum

## Development

### Project Structure

```
src/
├── consumer.py           # Main consumer loop
├── event_processor.py    # Event routing and handlers
├── database_client.py    # HTTP client for Database Service
└── config.py            # Settings
```

### Adding New Event Handler

```python
# In event_processor.py
async def handle_custom_event(self, event: UserEventMessage):
    """Handle CUSTOM_EVENT"""
    keycloak_id = event.keycloak_id
    
    # Process event
    result = await self.db_client.custom_operation(keycloak_id)
    
    # Log activity
    await self.db_client.log_activity(
        user_id=result['id'],
        activity_type='CUSTOM_EVENT',
        description='Custom event processed'
    )
    
    logger.info(f"Custom event processed: {keycloak_id}")
```

## Scaling

### Multiple Consumers

Deploy multiple instances for parallel processing:

```bash
# Docker Swarm
docker service scale cityairq_user-profile-service=5

# Docker Compose
docker compose -f deploy/docker-compose.dev.yml up -d --scale user-profile-service=5
```

Each instance joins the same consumer group and processes different partitions.

### Consumer Group Rebalancing

When adding/removing consumers:
- Kafka automatically rebalances partitions
- Some consumers may pause briefly during rebalance
- Processing continues automatically after rebalance

## Monitoring

### Consumer Lag

Check if consumer is keeping up:

```bash
docker exec cityairq-kafka kafka-consumer-groups \
  --describe \
  --group user-profile-service-group \
  --bootstrap-server localhost:9092
```

Output shows:
- Current offset
- Log end offset
- Lag (messages behind)

### Processing Metrics

Check logs for:
- Messages processed per minute
- Error rate
- Average processing time

## Troubleshooting

### Consumer not processing

```bash
# Check if consumer is running
docker ps | grep user-profile-service

# View logs
docker logs cityairq-user-profile-service

# Check consumer group
docker exec cityairq-kafka kafka-consumer-groups --list --bootstrap-server localhost:9092
```

### Messages stuck in topic

```bash
# Check consumer lag
docker exec cityairq-kafka kafka-consumer-groups \
  --describe \
  --group user-profile-service-group \
  --bootstrap-server localhost:9092

# If lag is growing, check:
# 1. Consumer logs for errors
# 2. Database Service availability
# 3. Network connectivity
```

### Duplicate processing

Consumer uses manual commit to prevent duplicates. If you see duplicates:
- Check if consumer is crashing before commit
- Verify Database Service has proper duplicate handling

### Reprocess messages

```bash
# Reset consumer group to beginning
docker exec cityairq-kafka kafka-consumer-groups \
  --reset-offsets \
  --to-earliest \
  --group user-profile-service-group \
  --topic user_topic \
  --execute \
  --bootstrap-server localhost:9092

# Or reset to specific offset
docker exec cityairq-kafka kafka-consumer-groups \
  --reset-offsets \
  --to-offset 100 \
  --group user-profile-service-group \
  --topic user_topic \
  --execute \
  --bootstrap-server localhost:9092
```

## Performance

### Throughput

Single consumer processes:
- ~100-200 messages/second
- Depends on Database Service response time
- Network latency affects performance

### Optimization

Increase throughput by:
1. Scaling to multiple consumers
2. Increasing max_poll_records
3. Optimizing Database Service queries
4. Using connection pooling

## Dependencies

- kafka-python==2.0.2
- httpx==0.26.0
- pydantic==2.5.3

## References

- Kafka Consumer Documentation: https://kafka-python.readthedocs.io/en/master/apidoc/KafkaConsumer.html
- Consumer Groups: https://kafka.apache.org/documentation/#consumerconfigs
