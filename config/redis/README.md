# Redis Configuration

Redis provides high-performance in-memory caching for CityAirQ.

## Purpose

Caching layer to reduce database load and improve response times:
- JWT public key caching (future)
- Session data storage (future)
- Rate limiting counters (future)
- Temporary data storage

Currently deployed and ready for integration.

## Configuration

### Memory Settings

- Max Memory: 256MB
- Eviction Policy: allkeys-lru (Least Recently Used)
- Persistence: Disabled (cache-only mode)

### Security

- Password protected: redis_password_2025
- Bind address: 0.0.0.0 (accessible within Docker network)
- Protected mode: Enabled

## Access

```bash
# Connect to Redis CLI
docker exec -it cityairq-redis redis-cli -a redis_password_2025

# Or with environment variable (no password warning)
docker exec -e REDISCLI_AUTH=redis_password_2025 -it cityairq-redis redis-cli
```

## Commands

### Basic Operations

```bash
# Set key-value
docker exec -e REDISCLI_AUTH=redis_password_2025 cityairq-redis redis-cli SET mykey "myvalue"

# Get value
docker exec -e REDISCLI_AUTH=redis_password_2025 cityairq-redis redis-cli GET mykey

# Set with expiration (seconds)
docker exec -e REDISCLI_AUTH=redis_password_2025 cityairq-redis redis-cli SETEX mykey 3600 "expires in 1 hour"

# Delete key
docker exec -e REDISCLI_AUTH=redis_password_2025 cityairq-redis redis-cli DEL mykey

# Check if key exists
docker exec -e REDISCLI_AUTH=redis_password_2025 cityairq-redis redis-cli EXISTS mykey
```

### Monitoring

```bash
# Ping
docker exec -e REDISCLI_AUTH=redis_password_2025 cityairq-redis redis-cli PING

# Get all keys (use carefully in production)
docker exec -e REDISCLI_AUTH=redis_password_2025 cityairq-redis redis-cli KEYS '*'

# Get info
docker exec -e REDISCLI_AUTH=redis_password_2025 cityairq-redis redis-cli INFO

# Memory usage
docker exec -e REDISCLI_AUTH=redis_password_2025 cityairq-redis redis-cli INFO memory

# Monitor real-time commands
docker exec -e REDISCLI_AUTH=redis_password_2025 -it cityairq-redis redis-cli MONITOR
```

### Flush Data

```bash
# Clear all data
docker exec -e REDISCLI_AUTH=redis_password_2025 cityairq-redis redis-cli FLUSHALL

# Clear current database only
docker exec -e REDISCLI_AUTH=redis_password_2025 cityairq-redis redis-cli FLUSHDB
```

## Usage Examples

### JWT Public Key Caching (Planned)

```python
import redis

r = redis.Redis(
    host='redis',
    port=6379,
    password='redis_password_2025',
    decode_responses=True
)

# Cache Keycloak public key for 1 hour
r.setex('keycloak:public_key', 3600, public_key_content)

# Retrieve cached key
cached_key = r.get('keycloak:public_key')
if cached_key:
    # Use cached key
    pass
else:
    # Fetch from Keycloak and cache
    pass
```

### Session Management (Planned)

```python
import json

# Store user session for 30 minutes
session_data = {'user_id': '123', 'role': 'admin'}
r.setex(f'session:{session_id}', 1800, json.dumps(session_data))

# Retrieve session
session = r.get(f'session:{session_id}')
if session:
    user_data = json.loads(session)
```

### Rate Limiting (Planned)

```python
# Limit to 100 requests per minute
minute = datetime.now().strftime('%Y%m%d%H%M')
key = f'ratelimit:{user_id}:{minute}'

requests = r.incr(key)
r.expire(key, 60)  # Expire after 60 seconds

if requests > 100:
    raise RateLimitExceeded()
```

## Configuration File

### redis.conf

Key settings:

```conf
# Memory
maxmemory 256mb
maxmemory-policy allkeys-lru

# Persistence (disabled for cache)
save ""
appendonly no

# Network
bind 0.0.0.0
protected-mode yes
port 6379

# Logging
loglevel notice
```

## Integration

Services that will use Redis:
- Gateway - Cache JWT public keys, rate limiting
- Database Service - Cache frequent queries
- React Client - Session storage (via Gateway API)

## Data Types

Redis supports multiple data structures:

```bash
# Strings
SET key "value"

# Hashes (objects)
HSET user:123 name "John" email "john@example.com"
HGETALL user:123

# Lists (queues)
LPUSH queue:tasks "task1"
RPOP queue:tasks

# Sets (unique values)
SADD tags:post1 "redis" "cache"
SMEMBERS tags:post1

# Sorted Sets (ranked data)
ZADD leaderboard 100 "player1"
ZRANGE leaderboard 0 -1 WITHSCORES
```

## Performance

### Benchmarking

```bash
# Run performance test
docker exec cityairq-redis redis-benchmark -a redis_password_2025 -n 10000 -q
```

### Monitoring Metrics

- Operations per second
- Memory usage
- Hit/miss ratio
- Connected clients
- Evicted keys

## Troubleshooting

### Connection refused

```bash
# Check Redis is running
docker exec cityairq-redis redis-cli -a redis_password_2025 PING

# View logs
docker logs cityairq-redis
```

### Out of memory

```bash
# Check current memory usage
docker exec -e REDISCLI_AUTH=redis_password_2025 cityairq-redis redis-cli INFO memory

# Flush data if needed
docker exec -e REDISCLI_AUTH=redis_password_2025 cityairq-redis redis-cli FLUSHALL
```

### Password authentication failed

Verify REDIS_PASSWORD in .env matches docker-compose configuration.

## Security Notes

### Production

Before production:
1. Change default password
2. Use Redis AUTH with strong password
3. Enable SSL/TLS
4. Restrict network access
5. Disable dangerous commands (FLUSHALL, FLUSHDB, CONFIG)

## References

- Redis Documentation: https://redis.io/documentation
- Redis Commands: https://redis.io/commands
- Python Redis Client: https://redis-py.readthedocs.io
