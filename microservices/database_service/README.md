# Database Service

Centralized database access layer providing REST API for PostgreSQL operations.

## Purpose

Database Service acts as:
- Single point of access to PostgreSQL
- Data validation layer using Pydantic
- Transaction management
- Query optimization with connection pooling

## Architecture

```
User Profile Service → Database Service → PostgreSQL
Gateway (future) ────→
React Client (future) →
```

All database operations go through this service to maintain data consistency and security.

## Endpoints

### Health Check

```bash
GET /health
```

Returns database connectivity status.

### Users

```bash
GET /users                      # List all users
GET /users/{id}                # Get user by ID
GET /users/keycloak/{id}       # Get user by Keycloak ID
GET /users/email/{email}       # Get user by email
POST /users                    # Create new user
PUT /users/{id}                # Update user
PUT /users/{id}/role           # Update user role
PUT /users/{id}/last-login     # Update last login timestamp
DELETE /users/{id}             # Soft delete user (set active=false)
```

### Statistics

```bash
GET /statistics                # User statistics (total, active, by role)
```

### User Activity

```bash
POST /users/{id}/activities    # Log user activity
GET /users/{id}/activities     # Get user activity history
```

### API Documentation

```bash
GET /docs      # Swagger UI
GET /redoc     # ReDoc alternative
```

## Commands

### Run Locally

```bash
cd microservices/database_service

# Install dependencies
pip install -r requirements.txt

# Start service
python -m uvicorn src.database_service:app --host 0.0.0.0 --port 8002
```

### Run with Docker

```bash
# Build image
docker build -t cityairq-database-service:latest .

# Run container
docker run -p 8002:8002 \
  -e POSTGRES_HOST=postgres \
  -e POSTGRES_DB=cityairq \
  cityairq-database-service:latest
```

### Test Endpoints

```bash
# Health check
curl http://localhost:8002/health

# Get all users
curl http://localhost:8002/users

# Get user by Keycloak ID
curl http://localhost:8002/users/keycloak/admin-001

# Create user
curl -X POST http://localhost:8002/users \
  -H "Content-Type: application/json" \
  -d '{
    "keycloak_id": "test-123",
    "email": "test@example.com",
    "username": "testuser",
    "first_name": "Test",
    "last_name": "User",
    "role": "viewer"
  }'

# Update role
curl -X PUT http://localhost:8002/users/USER_ID/role \
  -H "Content-Type: application/json" \
  -d '{"role": "editor"}'

# Get statistics
curl http://localhost:8002/statistics
```

## Configuration

### Environment Variables

```bash
SERVICE_PORT=8002
LOG_LEVEL=INFO
ENVIRONMENT=development

# PostgreSQL
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_DB=cityairq
POSTGRES_USER=cityairq_user
POSTGRES_PASSWORD=cityairq_password_2025

# Database Pool
DB_POOL_SIZE=20
DB_MAX_OVERFLOW=10
DB_POOL_RECYCLE=3600
```

### Connection Pooling

SQLAlchemy connection pool:
- Pool Size: 20 connections
- Max Overflow: 10 additional connections
- Recycle: 3600 seconds (1 hour)
- Pre-ping: True (validates connections)

## Data Models

### User

```python
{
  "id": "uuid",
  "keycloak_id": "string (unique)",
  "email": "email (unique)",
  "username": "string (unique)",
  "first_name": "string",
  "last_name": "string",
  "role": "viewer|editor|admin",
  "active": true,
  "email_verified": false,
  "created_at": "datetime",
  "updated_at": "datetime",
  "last_login": "datetime|null"
}
```

### UserProfile

Automatically created via database trigger when user is created.

### UserActivity

```python
{
  "id": "uuid",
  "user_id": "uuid",
  "activity_type": "string",
  "activity_description": "string",
  "ip_address": "string|null",
  "user_agent": "string|null",
  "created_at": "datetime"
}
```

## Database Operations

### Create User

Endpoint: POST /users

Validates:
- Email format
- Username length
- Role enum (viewer, editor, admin)
- Keycloak ID uniqueness

Creates:
- User record
- User profile (via trigger)

### Update User

Endpoint: PUT /users/{id}

Allows updates to:
- first_name, last_name
- email (with uniqueness check)
- email_verified status

Does NOT allow:
- Changing keycloak_id
- Direct role changes (use role endpoint)

### Update Role

Endpoint: PUT /users/{id}/role

Validates:
- Role is one of: viewer, editor, admin
- User exists

Logs:
- Activity record with role change

### Soft Delete

Endpoint: DELETE /users/{id}

Does NOT remove from database. Instead:
- Sets active = false
- Preserves all data for audit
- User cannot login

## Integration

### User Profile Service

Primary consumer of this API:
- Creates users from USER_REGISTERED events
- Updates login timestamps
- Changes roles
- Logs all activities

### Future Consumers

- Gateway Service (JWT validation, user lookup)
- React Client (user management UI)

## Development

### Project Structure

```
src/
├── database_service.py    # FastAPI app
├── models.py              # SQLAlchemy models
├── schemas.py             # Pydantic schemas
├── database.py            # Database connection
└── config.py              # Settings
```

### Adding New Endpoint

```python
# In database_service.py
@app.get("/users/{user_id}/custom")
def get_custom_data(user_id: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {"data": user.custom_field}
```

## Performance

### Query Optimization

Indexed fields:
- users.keycloak_id
- users.email
- users.active
- user_activity.user_id

### Connection Pooling

Reduces overhead by reusing database connections.

### Prepared Statements

SQLAlchemy uses prepared statements for all queries.

## Monitoring

### View Logs

```bash
# Docker Compose
docker compose -f deploy/docker-compose.dev.yml logs database-service -f

# Docker Swarm
docker service logs cityairq_database-service -f
```

### Database Statistics

Check connection pool:

```python
# Add to /health endpoint
engine.pool.size()        # Current connections
engine.pool.overflow()    # Overflow connections
```

### Query Performance

Enable query logging in development:

```python
# In database.py
engine = create_engine(DATABASE_URL, echo=True)  # Logs all queries
```

## Troubleshooting

### Service won't start

```bash
# Check PostgreSQL is running
docker exec cityairq-postgres pg_isready -U cityairq_user

# View logs
docker logs cityairq-database-service

# Test connection manually
docker exec cityairq-postgres psql -U cityairq_user -d cityairq -c "SELECT 1;"
```

### Connection pool exhausted

```bash
# Check active connections in PostgreSQL
docker exec cityairq-postgres psql -U cityairq_user -d cityairq -c "
SELECT count(*) FROM pg_stat_activity WHERE datname = 'cityairq';
"

# Increase pool size in .env
DB_POOL_SIZE=50
DB_MAX_OVERFLOW=20
```

### Slow queries

```bash
# Enable query logging
# Check logs for slow queries
# Add indexes if needed

docker exec cityairq-postgres psql -U cityairq_user -d cityairq -c "
CREATE INDEX idx_custom_field ON users(custom_field);
"
```

### Port 8002 in use

```bash
# Find process
sudo lsof -i :8002

# Kill process
kill -9 PID
```

## Security

### SQL Injection Prevention

SQLAlchemy ORM prevents SQL injection by:
- Using parameterized queries
- Escaping user input
- Type validation via Pydantic

### Access Control

Current: No authentication (internal service)

Future: Add API key authentication for service-to-service calls.

### Data Validation

All inputs validated with Pydantic:
- Email format
- String lengths
- Enum values
- Required fields

## Dependencies

- fastapi==0.109.0
- uvicorn[standard]==0.27.0
- sqlalchemy==2.0.25
- psycopg2-binary==2.9.9
- pydantic==2.5.3

## References

- FastAPI Documentation: https://fastapi.tiangolo.com
- SQLAlchemy Documentation: https://docs.sqlalchemy.org
- Pydantic Documentation: https://docs.pydantic.dev
- PostgreSQL Documentation: https://www.postgresql.org/docs/
