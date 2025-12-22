# QuestDB Configuration

Time-series database optimized for air quality sensor data storage and analysis.

## Purpose

QuestDB stores sensor readings with high-performance time-series capabilities:
- Partitioned by day for efficient querying
- Optimized for INSERT and SELECT operations
- PostgreSQL wire protocol compatibility
- Sub-millisecond query performance

## Schema

```sql
CREATE TABLE air_quality_readings (
    sensor_id SYMBOL,
    timestamp TIMESTAMP,
    location_lat DOUBLE,
    location_lon DOUBLE,
    pm10 DOUBLE,
    pm25 DOUBLE,
    no2 DOUBLE,
    so2 DOUBLE,
    o3 DOUBLE,
    co DOUBLE,
    temperature DOUBLE,
    humidity DOUBLE,
    pressure DOUBLE
) timestamp(timestamp) PARTITION BY DAY;
```

**Key Features:**
- `SYMBOL` type for sensor_id (indexed, efficient storage)
- `timestamp(timestamp)` designates time column
- `PARTITION BY DAY` creates daily partitions

## Access

### Web Console
```
URL: http://localhost:9000
User: admin
Password: quest
```

Features:
- SQL editor with syntax highlighting
- Real-time query execution
- Table browser
- System metrics

### PostgreSQL Protocol (Port 8812)
```bash
# Using psql
psql -h localhost -p 8812 -U admin -d qdb

# Using Python psycopg2
import psycopg2
conn = psycopg2.connect(
    host='localhost',
    port=8812,
    user='admin',
    password='quest',
    database='qdb'
)
```

### InfluxDB Line Protocol (Port 9009)
High-throughput ingestion:
```bash
echo "air_quality,sensor_id=sensor001 pm10=35.5,pm25=18.2 $(date +%s)000000000" | \
  nc localhost 9009
```

## Configuration

### Environment Variables
```yaml
QDB_TELEMETRY_ENABLED: "false"  # Disable telemetry
QDB_HTTP_MIN_ENABLED: "true"    # Enable HTTP server
```

### Volume Mount
```yaml
volumes:
  - questdb-data:/var/lib/questdb
```

Data persisted in:
- `/var/lib/questdb/db` - Database files
- `/var/lib/questdb/conf` - Configuration

## Integration

### Data Provider Service
Connects via PostgreSQL protocol:
```python
from questdb_client import QuestDBClient

client = QuestDBClient(host='questdb', port=8812)
await client.insert_reading(sensor_data)
```

### Query Examples

**Latest readings:**
```sql
SELECT * FROM air_quality_readings
ORDER BY timestamp DESC
LIMIT 100;
```

**Hourly averages:**
```sql
SELECT 
    sensor_id,
    sample_by(1h, timestamp) as hour,
    AVG(pm10) as avg_pm10,
    AVG(pm25) as avg_pm25,
    AVG(no2) as avg_no2
FROM air_quality_readings
WHERE timestamp > dateadd('d', -7, now())
SAMPLE BY 1h;
```

**Sensor statistics:**
```sql
SELECT 
    sensor_id,
    COUNT(*) as reading_count,
    MIN(pm10) as min_pm10,
    MAX(pm10) as max_pm10,
    AVG(pm10) as avg_pm10
FROM air_quality_readings
WHERE timestamp > dateadd('d', -1, now())
GROUP BY sensor_id;
```

## Performance

### Ingestion Rate
- Single thread: ~100K rows/sec
- Multiple threads: 1M+ rows/sec

### Query Performance
- Time-range scans: Sub-millisecond
- Aggregations: Optimized with SIMD
- Joins: Efficient symbol joins

### Storage
- Compression: ~10x compared to raw CSV
- Partitioning: Automatic cleanup of old data

## Monitoring

### Health Check
```bash
curl http://localhost:9000
```

### Metrics
```sql
-- Table size
SELECT table_name, size FROM tables();

-- Partition info
SELECT * FROM table_partitions('air_quality_readings');

-- Memory usage
SELECT * FROM sys.memory;
```

## Troubleshooting

### Container won't start
```bash
docker logs cityairq-questdb

# Check permissions
docker exec cityairq-questdb ls -la /var/lib/questdb
```

### Cannot connect on port 8812
```bash
# Verify PostgreSQL wire protocol is enabled
docker exec cityairq-questdb grep pg.enabled /var/lib/questdb/conf/server.conf
```

### Slow queries
```sql
-- Check table statistics
SHOW TABLES;

-- Analyze query plan
EXPLAIN SELECT * FROM air_quality_readings WHERE sensor_id='sensor001';
```

### Disk space
```sql
-- Check partition sizes
SELECT * FROM table_partitions('air_quality_readings')
ORDER BY timestamp DESC;

-- Drop old partitions
ALTER TABLE air_quality_readings DROP PARTITION 
WHERE timestamp < dateadd('d', -30, now());
```

## References

- [QuestDB Documentation](https://questdb.io/docs/)
- [Time-series Functions](https://questdb.io/docs/reference/function/aggregation/)
- [SQL Extensions](https://questdb.io/docs/reference/sql/select/)
- [PostgreSQL Compatibility](https://questdb.io/docs/reference/api/postgres/)
