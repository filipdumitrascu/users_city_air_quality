# Ingest Service

Air quality sensor data ingestion with WHO threshold validation and Kafka publishing.

## Purpose

Receives sensor readings via REST API, validates against WHO air quality guidelines, and publishes to Kafka for asynchronous processing.

**Key Responsibilities:**
- HTTP endpoint for sensor data submission
- Real-time validation (PM10, PM2.5, NO2, SO2, O3)
- Kafka message publishing
- Data normalization and timestamping

## Commands

### Local Development
```bash
# Install dependencies
cd microservices/ingest_service
pip install -r requirements.txt

# Run service
python -m uvicorn src.ingest_service:app --host 0.0.0.0 --port 8003 --reload
```

### Docker
```bash
# Build image
docker build -t cityairq-ingest-service:latest \
  -f microservices/ingest_service/Dockerfile .

# Run container
docker run -d --name ingest-service \
  -p 8003:8003 \
  -e KAFKA_BOOTSTRAP_SERVERS=kafka:29092 \
  -e KAFKA_SENSOR_TOPIC=sensor_data_topic \
  --network cityairq_backend-network \
  cityairq-ingest-service:latest
```

### API Usage

**Submit Reading:**
```bash
curl -X POST http://localhost:8003/readings \
  -H "Content-Type: application/json" \
  -d '{
    "sensor_id": "bucuresti-001",
    "timestamp": "2025-01-06T12:00:00Z",
    "location_lat": 44.4268,
    "location_lon": 26.1025,
    "pm10": 35.5,
    "pm25": 18.2,
    "no2": 42.1,
    "so2": 15.3,
    "o3": 65.8,
    "co": 0.8,
    "temperature": 22.5,
    "humidity": 65.0,
    "pressure": 1013.25
  }'

# Response: 202 Accepted
{
  "status": "accepted",
  "reading_id": "uuid",
  "sensor_id": "bucuresti-001",
  "timestamp": "2025-01-06T12:00:00Z",
  "message": "Reading accepted for processing"
}
```

**Validate Parameters:**
```bash
curl "http://localhost:8003/readings/validate?pm10=35.5&pm25=18.2&no2=42.1"

# Response:
{
  "valid": true,
  "warnings": [],
  "errors": []
}
```

**Health Check:**
```bash
curl http://localhost:8003/health
```

## Configuration

### Environment Variables
```yaml
SERVICE_NAME: ingest-service
SERVICE_PORT: 8003
LOG_LEVEL: INFO                      # DEBUG, INFO, WARNING, ERROR
ENVIRONMENT: development             # development, production

# Kafka Configuration
KAFKA_BOOTSTRAP_SERVERS: kafka:29092
KAFKA_SENSOR_TOPIC: sensor_data_topic
```

### Validation Thresholds (WHO Guidelines)

| Parameter | Warning (µg/m^3) | Critical (µg/m^3) | Period |
|-----------|----------------|------------------|--------|
| PM10 | 50 | 500 | 24-hour |
| PM2.5 | 25 | 250 | 24-hour |
| NO2 | 200 | 400 | 1-hour |
| SO2 | 500 | 500 | 10-minute |
| O3 | 100 | 240 | 8-hour |

## Integration

### With Kafka
Publishes messages to `sensor_data_topic`:
```json
{
  "reading_id": "uuid",
  "sensor_id": "sensor-001",
  "timestamp": "2025-01-06T12:00:00Z",
  "location_lat": 44.4268,
  "location_lon": 26.1025,
  "pm10": 35.5,
  "pm25": 18.2,
  "no2": 42.1,
  "so2": 15.3,
  "o3": 65.8,
  "co": 0.8,
  "temperature": 22.5,
  "humidity": 65.0,
  "pressure": 1013.25
}
```

### With Data Provider
Data Provider Service consumes from Kafka and stores in QuestDB.

### Flow
```
Sensor → POST /readings → Validation → Kafka → Data Provider → QuestDB
                             ↓
                        202 Accepted (immediate response)
```

## Validation Logic

### Required Fields
- `sensor_id`: String, 1-50 characters
- `location_lat`: Float, -90 to 90
- `location_lon`: Float, -180 to 180
- `pm10`: Float, ≥ 0
- `pm25`: Float, ≥ 0
- `no2`: Float, ≥ 0

### Optional Fields
- `so2`, `o3`, `co`: Validated if provided
- `temperature`, `humidity`, `pressure`: Range checks
- `timestamp`: Defaults to current UTC time

### Error Responses

**422 Validation Error:**
```json
{
  "detail": [
    {
      "loc": ["body", "pm10"],
      "msg": "PM10 exceeds maximum threshold (500 µg/m³)",
      "type": "value_error"
    }
  ]
}
```

**503 Service Unavailable:**
```json
{
  "detail": "Kafka publisher not available"
}
```

## Troubleshooting

### Service won't start
```bash
docker logs cityairq-ingest-service

# Check Kafka connectivity
docker exec cityairq-ingest-service curl kafka:29092
```

### Validation fails unexpectedly
```bash
# Test validation endpoint directly
curl "http://localhost:8003/readings/validate?pm10=35&pm25=18&no2=42"

# Check logs
docker logs cityairq-ingest-service | grep -i validation
```

### Messages not reaching Kafka
```bash
# Verify Kafka topic exists
docker exec cityairq-kafka kafka-topics --list --bootstrap-server localhost:9092

# Check Kafka consumer lag
docker exec cityairq-kafka kafka-consumer-groups \
  --bootstrap-server localhost:9092 \
  --describe --group data-provider-group
```

### High latency
```bash
# Check Kafka producer settings
docker exec cityairq-ingest-service env | grep KAFKA

# Monitor response times
curl -w "@curl-format.txt" -o /dev/null -s http://localhost:8003/readings
```

## References

- [WHO Air Quality Guidelines](https://www.who.int/news-room/fact-sheets/detail/ambient-(outdoor)-air-quality-and-health)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Pydantic Validators](https://docs.pydantic.dev/latest/usage/validators/)
- [Kafka Python Client](https://kafka-python.readthedocs.io/)
