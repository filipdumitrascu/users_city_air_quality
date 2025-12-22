# Data Provider Service

Kafka consumer + QuestDB storage + REST API for air quality data retrieval.

## Purpose

Consumes sensor readings from Kafka, persists to QuestDB time-series database, and provides REST API for historical data queries.

**Key Responsibilities:**
- Kafka consumer (sensor_data_topic)
- QuestDB writer with connection pooling
- REST API for queries (filtering, pagination, aggregation)
- Sensor catalog management

## Commands

### Local Development
```bash
# Install dependencies
cd microservices/data_provider_service
pip install -r requirements.txt

# Run service
python -m uvicorn src.data_provider:app --host 0.0.0.0 --port 8004 --reload
```

### Docker
```bash
# Build image
docker build -t cityairq-data-provider:latest \
  -f microservices/data_provider_service/Dockerfile .

# Run container
docker run -d --name data-provider \
  -p 8004:8004 \
  -e KAFKA_BOOTSTRAP_SERVERS=kafka:29092 \
  -e QUESTDB_HOST=questdb \
  -e QUESTDB_PORT=8812 \
  --network cityairq_backend-network \
  cityairq-data-provider:latest
```

### API Usage

**Query Readings:**
```bash
# All readings (last 100)
curl http://localhost:8004/readings

# Filter by sensor
curl "http://localhost:8004/readings?sensor_id=bucuresti-001"

# Time range
curl "http://localhost:8004/readings?start_time=2025-01-01T00:00:00Z&end_time=2025-01-07T00:00:00Z"

# Pagination
curl "http://localhost:8004/readings?limit=50&offset=100"
```

**Latest Readings:**
```bash
# Latest 10 from all sensors
curl http://localhost:8004/readings/latest

# Latest from specific sensor
curl "http://localhost:8004/readings/latest?sensor_id=bucuresti-001&limit=20"
```

**Statistics:**
```bash
# Daily averages
curl "http://localhost:8004/readings/statistics?sensor_id=bucuresti-001&period=day"

# Hourly aggregation
curl "http://localhost:8004/readings/statistics?sensor_id=bucuresti-001&period=hour&start_time=2025-01-06T00:00:00Z"
```

**List Sensors:**
```bash
curl http://localhost:8004/sensors

# Response:
{
  "status": "success",
  "count": 5,
  "sensors": [
    "bucuresti-001",
    "bucuresti-002",
    "cluj-001"
  ]
}
```

**Delete Old Data:**
```bash
# Delete readings older than 30 days
curl -X DELETE "http://localhost:8004/readings?before_time=2024-12-06T00:00:00Z"
```

## Configuration

### Environment Variables
```yaml
SERVICE_NAME: data-provider-service
SERVICE_PORT: 8004
LOG_LEVEL: INFO
ENVIRONMENT: development

# QuestDB Configuration
QUESTDB_HOST: questdb
QUESTDB_PORT: 8812                   # PostgreSQL wire protocol port

# Kafka Configuration
KAFKA_BOOTSTRAP_SERVERS: kafka:29092
KAFKA_SENSOR_TOPIC: sensor_data_topic
KAFKA_CONSUMER_GROUP: data-provider-group
```

### QuestDB Connection
```python
QuestDBClient(
    host='questdb',
    port=8812,              # PostgreSQL protocol
    user='admin',
    password='quest',
    database='qdb'
)
```

## Integration

### With Kafka (Consumer)
Subscribes to `sensor_data_topic`:
- Consumer group: `data-provider-group`
- Manual offset commit after successful write
- Auto-commit disabled for reliability

**Processing Flow:**
1. Receive message from Kafka
2. Parse and validate JSON
3. Write to QuestDB
4. Commit offset
5. Log success/failure

### With QuestDB (Writer)
```python
async def insert_reading(data):
    query = """
        INSERT INTO air_quality_readings 
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    cursor.execute(query, values)
```

### With Clients (REST API)
Response format:
```json
{
  "status": "success",
  "count": 10,
  "readings": [...],
  "filters": {
    "sensor_id": "bucuresti-001",
    "start_time": null,
    "end_time": null
  },
  "pagination": {
    "limit": 100,
    "offset": 0
  }
}
```

## Query Examples

### Basic Queries
```python
# Python example
import httpx

async with httpx.AsyncClient() as client:
    # Get latest readings
    response = await client.get(
        "http://localhost:8004/readings/latest",
        params={"limit": 10}
    )
    readings = response.json()["readings"]
```

### Filtering
```bash
# Multiple filters
curl "http://localhost:8004/readings?\
sensor_id=bucuresti-001&\
start_time=2025-01-06T00:00:00Z&\
end_time=2025-01-07T00:00:00Z&\
limit=1000"
```

### Aggregation Periods
- `hour` - Hourly averages
- `day` - Daily averages (default)
- `week` - Weekly aggregates
- `month` - Monthly statistics

## Troubleshooting

### Consumer not receiving messages
```bash
# Check Kafka connection
docker logs cityairq-data-provider-service | grep -i kafka

# Verify topic exists
docker exec cityairq-kafka kafka-topics --list --bootstrap-server localhost:9092

# Check consumer group lag
docker exec cityairq-kafka kafka-consumer-groups \
  --bootstrap-server localhost:9092 \
  --describe --group data-provider-group
```

### QuestDB connection fails
```bash
# Test connection
docker exec cityairq-data-provider-service \
  python -c "import psycopg2; psycopg2.connect(host='questdb', port=8812, user='admin')"

# Check QuestDB status
docker logs cityairq-questdb

# Verify port accessibility
docker exec cityairq-data-provider-service nc -zv questdb 8812
```

### No data in queries
```bash
# Check if table exists
docker exec cityairq-questdb \
  psql -h localhost -p 8812 -U admin -d qdb -c "\dt"

# Count rows
docker exec cityairq-questdb \
  psql -h localhost -p 8812 -U admin -d qdb \
  -c "SELECT COUNT(*) FROM air_quality_readings;"

# Check recent insertions
docker logs cityairq-data-provider-service | grep "Stored reading"
```

### Slow queries
```bash
# Check table size
curl "http://localhost:9000/exec?query=SELECT COUNT(*) FROM air_quality_readings"

# Analyze partition distribution
curl "http://localhost:9000/exec?query=SELECT * FROM table_partitions('air_quality_readings')"

# Monitor query performance
docker logs cityairq-data-provider-service | grep "Query failed"
```

### Memory issues
```bash
# Check container stats
docker stats cityairq-data-provider-service

# Increase memory limit (docker-compose)
deploy:
  resources:
    limits:
      memory: 512M  # Increase from 256M
```

## Performance

### Throughput
- Single consumer: ~1000 messages/sec
- Write batching: Disabled (for data consistency)
- Connection pooling: Enabled

### Query Performance
- Recent data (last 24h): Sub-second
- Historical queries: 1-5 seconds
- Aggregations: Optimized by QuestDB

### Scaling
```bash
# Scale consumers for higher throughput
docker service scale cityairq_data-provider-service=5

# Kafka automatically rebalances partitions
```

## References

- [QuestDB PostgreSQL API](https://questdb.io/docs/reference/api/postgres/)
- [Kafka Python Consumer](https://kafka-python.readthedocs.io/en/master/apidoc/KafkaConsumer.html)
- [FastAPI Background Tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/)
- [Psycopg2 Documentation](https://www.psycopg.org/docs/)
