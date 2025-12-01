# Common - Shared Kafka Library

Shared Python library for Kafka messaging used across CityAirQ microservices. Provides publisher/subscriber pattern similar to Google Pub/Sub.

## Purpose

Centralized Kafka client implementation that abstracts message publishing and consumption logic. Used by Gateway (producer) and User Profile Service (consumer).

## Components

### kafka_client.py

**KafkaPublisher** - Publishes messages to Kafka topics
- Configured with `acks='all'` for reliability
- Uses gzip compression
- 3 retries with timeout
- JSON serialization

**KafkaSubscriber** - Consumes messages from Kafka topics
- Async callback processing
- Manual offset commit (only on success)
- Consumer group management
- Error handling with retry logic

### message_schemas.py

**EventType** - Enum of supported events:
- USER_REGISTERED
- USER_LOGIN
- USER_LOGOUT
- ROLE_UPDATED
- PROFILE_UPDATED
- PASSWORD_CHANGED
- EMAIL_VERIFIED
- USER_DEACTIVATED

**UserEventMessage** - Pydantic model for user events:
- event_type: EventType
- event_id: UUID
- timestamp: datetime
- keycloak_id: str
- Optional fields: email, username, role, etc.

**AirQualityDataMessage** - Prepared for sensor data (future use)

## Usage

### Publishing Messages

```python
from common import KafkaPublisher, UserEventMessage, EventType

# Create publisher
publisher = KafkaPublisher(
    bootstrap_servers='kafka:29092',
    client_id='gateway-service'
)

# Create message
message = UserEventMessage(
    event_type=EventType.USER_REGISTERED,
    keycloak_id='user-123',
    email='user@example.com',
    role='viewer'
)

# Publish
publisher.publish_message('user_topic', message.model_dump())
```

### Consuming Messages

```python
from common import KafkaSubscriber

async def process_message(message):
    event_data = message.value
    print(f"Received: {event_data['event_type']}")
    # Process event...
    return True  # Return True to commit offset

# Create subscriber
subscriber = KafkaSubscriber(
    topic='user_topic',
    group_id='my-consumer-group',
    process_message=process_message,
    bootstrap_servers='kafka:29092'
)

# Start consuming
await subscriber.start_subscriber()
```

## Configuration

### Environment Variables

```bash
KAFKA_BOOTSTRAP_SERVERS=kafka:29092  # Kafka broker address
KAFKA_USER_TOPIC=user_topic          # Topic name
```

### Consumer Group

Each consumer must have a unique group_id. Multiple consumers with the same group_id will share partitions (parallel processing).

## Error Handling

### Publisher
- Retries 3 times on failure
- Throws exception after max retries
- Blocks until message is sent or fails

### Subscriber
- Logs errors but continues consuming
- Does NOT commit offset on error (message will retry)
- Infinite retry for failed messages

## Testing

```python
# Test publisher
from common import KafkaPublisher

pub = KafkaPublisher(bootstrap_servers='localhost:9092')
pub.publish_message('test_topic', {'test': 'data'})

# Test subscriber
from common import KafkaSubscriber

async def test_callback(msg):
    print(msg.value)
    return True

sub = KafkaSubscriber('test_topic', 'test-group', test_callback, 'localhost:9092')
await sub.start_subscriber()
```

## Dependencies

- kafka-python==2.0.2
- pydantic==2.5.3

## Integration

Services using this library:
- Gateway (microservices/gateway) - Publisher
- User Profile Service (microservices/user_profile_service) - Subscriber

## References

- Kafka Python Documentation: https://kafka-python.readthedocs.io
- Pydantic Documentation: https://docs.pydantic.dev
