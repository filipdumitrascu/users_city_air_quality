# Common - Shared Libraries for CityAirQ

This directory contains shared code used across multiple microservices.

## Contents

### `kafka_client.py` - Kafka Publisher/Subscriber

Provides a clean abstraction over Apache Kafka, similar to Google Pub/Sub pattern.

**Classes:**
- `KafkaPublisher` - Publish messages to Kafka topics
- `KafkaSubscriber` - Subscribe to Kafka topics with async callbacks

**Example - Publishing:**
```python
from common import KafkaPublisher, UserEventMessage, EventType

publisher = KafkaPublisher(bootstrap_servers='kafka:29092')

message = UserEventMessage(
    event_type=EventType.USER_REGISTERED,
    event_id="550e8400-e29b-41d4-a716-446655440000",
    keycloak_id="keycloak-123",
    email="user@cityairq.com",
    role="viewer"
)

publisher.publish_message('user_topic', message)
publisher.close()
```

**Example - Subscribing:**
```python
from common import KafkaSubscriber
import asyncio

async def process_message(message):
    data = message.value
    print(f"Received: {data['event_type']}")
    # Process the message...

subscriber = KafkaSubscriber(
    topic='user_topic',
    group_id='user-profile-service',
    process_message=process_message
)

# Run subscriber
asyncio.run(subscriber.start_subscriber())
```

### `message_schemas.py` - Pydantic Message Models

**Classes:**
- `EventType` - Enum of user event types
- `UserEventMessage` - Schema for user_topic messages
- `AirQualityDataMessage` - Schema for sensor data (M3)

**Example:**
```python
from common import UserEventMessage, EventType
from datetime import datetime

message = UserEventMessage(
    event_type=EventType.USER_LOGIN,
    event_id="uuid-here",
    timestamp=datetime.utcnow(),
    keycloak_id="keycloak-123",
    email="user@test.com",
    ip_address="192.168.1.1"
)

# Serialize to dict
message_dict = message.model_dump(mode='json')

# Validate from dict
message = UserEventMessage(**message_dict)
```

## Installation

This is a local package. Services using it should:

1. Add to Python path:
```python
import sys
sys.path.insert(0, '/app/common')
```

2. Or install in development mode:
```bash
pip install -e /path/to/common
```

## Dependencies

```
kafka-python>=2.0.2
pydantic>=2.5.3
```

## Usage in Microservices

**Gateway (Producer):**
```python
from common import KafkaPublisher, UserEventMessage, EventType

publisher = KafkaPublisher()
# ... publish messages
```

**User-Profile-Service (Consumer):**
```python
from common import KafkaSubscriber

async def handle_user_event(message):
    # Process event
    pass

subscriber = KafkaSubscriber(
    topic='user_topic',
    group_id='user-profile-service',
    process_message=handle_user_event
)
```

## Configuration

Default Kafka bootstrap server: `kafka:29092` (Docker network)

For local development outside Docker, use: `localhost:9092`

## Error Handling

- Publisher: Retries 3 times, raises `KafkaError` on failure
- Subscriber: Logs errors, doesn't commit failed messages (will retry)
