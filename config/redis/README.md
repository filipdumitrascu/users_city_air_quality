# Redis Configuration

Redis is used as a caching layer for CityAirQ.

## Purpose

**M2 (Current):**
- Container running and ready
- Basic health checks

**M3 (Planned):**
- Cache Keycloak JWT public keys (reduce Keycloak calls)
- Session management (user sessions)
- Rate limiting (API throttling)
- Real-time data caching (air quality readings)

## Configuration

- **Image:** redis:7-alpine
- **Port:** 6379
- **Password:** redis_password_2025 (set in .env)
- **Max Memory:** 256MB
- **Eviction Policy:** allkeys-lru (Least Recently Used)

## Connection

### From Docker Network
```bash
redis://redis:6379
```

### From Host (localhost)
```bash
redis://localhost:6379
```

### Authentication
```bash
redis-cli -h localhost -p 6379 -a redis_password_2025
```

## Testing

### Health Check
```bash
docker exec cityairq-redis redis-cli ping
# Should return: PONG
```

### Set/Get Test
```bash
# Set a key
docker exec cityairq-redis redis-cli -a redis_password_2025 SET test_key "Hello Redis"

# Get the key
docker exec cityairq-redis redis-cli -a redis_password_2025 GET test_key

# Check all keys
docker exec cityairq-redis redis-cli -a redis_password_2025 KEYS '*'
```

### Monitor Commands
```bash
# Real-time monitoring
docker exec -it cityairq-redis redis-cli -a redis_password_2025 MONITOR

# Get info
docker exec cityairq-redis redis-cli -a redis_password_2025 INFO

# Check memory usage
docker exec cityairq-redis redis-cli -a redis_password_2025 INFO memory
```

## Data Types Support

Redis supports multiple data structures:
- Strings (simple key-value)
- Hashes (objects)
- Lists (queues)
- Sets (unique values)
- Sorted Sets (ranked data)
- Streams (event logs)

## M3 Usage Examples

### Cache JWT Public Key
```python
import redis

r = redis.Redis(host='redis', port=6379, password='redis_password_2025')

# Cache public key for 1 hour
r.setex('keycloak:public_key', 3600, public_key_content)

# Retrieve
cached_key = r.get('keycloak:public_key')
```

### Session Management
```python
# Store user session
r.setex(f'session:{session_id}', 1800, user_data)  # 30 min TTL

# Check if session exists
if r.exists(f'session:{session_id}'):
    user_data = r.get(f'session:{session_id}')
```

### Rate Limiting
```python
# Limit to 100 requests per minute per user
key = f'ratelimit:{user_id}:{minute}'
requests = r.incr(key)
r.expire(key, 60)

if requests > 100:
    raise RateLimitExceeded()
```

### Cache Air Quality Data
```python
# Cache latest readings for 5 minutes
r.setex('airquality:latest:bucharest', 300, json.dumps(readings))
```

## Persistence

**M2:** Disabled (cache-only mode)
**M3:** Can be enabled if needed for session persistence

## Security

- Password-protected (see .env)
- Bind to 0.0.0.0 (accessible only within Docker network)
- Protected mode enabled

## Monitoring (M3)

Integration with Prometheus for:
- Memory usage
- Hit/miss ratio
- Commands per second
- Connected clients

## Troubleshooting

**Redis not starting:**
```bash
docker logs cityairq-redis
```

**Connection refused:**
```bash
# Check if running
docker ps | grep redis

# Check network
docker network inspect deploy_backend-network
```

**Password authentication failed:**
Check REDIS_PASSWORD in .env matches docker-compose.dev.yml

**Out of memory:**
Increase maxmemory in redis.conf or docker-compose command
