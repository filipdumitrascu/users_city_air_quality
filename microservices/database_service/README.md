# Database Service

Centralized database access service for CityAirQ user management. Provides HTTP REST API endpoints for all database operations.

## Overview

The Database Service acts as an abstraction layer between microservices and PostgreSQL, implementing:
- Connection pooling (10 permanent connections, 20 overflow)
- SQLAlchemy ORM for type-safe database access
- Automatic transaction management
- User activity logging
- Health checks

## Architecture

```
Microservices → Database Service (HTTP) → PostgreSQL
                      ↓
                Connection Pool (30 max)
```

## Features

### User Management
- Create/Read/Update users
- Role management (viewer, editor, admin)
- User activation/deactivation (soft delete)
- Last login tracking

### User Profiles
- Customizable alert thresholds
- Language and timezone preferences
- Notification settings

### Activity Logging
- Automatic activity tracking
- Login/logout events
- Role changes
- Profile updates

## API Endpoints

### Health Check
```http
GET /health
```

### Users
```http
POST   /users/create                      # Create new user
GET    /users/keycloak/{keycloak_id}      # Get user by Keycloak ID
GET    /users/email/{email}               # Get user by email
GET    /users/{user_id}                   # Get user by UUID
PUT    /users/keycloak/{keycloak_id}/role # Update user role
PUT    /users/keycloak/{keycloak_id}/last-login  # Update last login
DELETE /users/keycloak/{keycloak_id}      # Deactivate user
GET    /users?active_only=true            # Get all users
GET    /users/role/{role}?active_only=true  # Get users by role
```

### User Profiles
```http
GET    /users/{user_id}/profile           # Get user profile
PUT    /users/{user_id}/profile           # Update user profile
```

### Activity Logging
```http
POST   /activity/log                      # Log user activity
GET    /activity/{user_id}?activity_type=login&limit=100  # Get activity history
```

### Statistics
```http
GET    /statistics                        # Get user statistics
```

## Request Examples

### Create User
```bash
curl -X POST http://database-service:8002/users/create \
  -H "Content-Type: application/json" \
  -d '{
    "keycloak_id": "uuid-from-keycloak",
    "email": "newuser@cityairq.com",
    "username": "newuser",
    "first_name": "New",
    "last_name": "User",
    "role": "viewer",
    "email_verified": true
  }'
```

### Get User by Keycloak ID
```bash
curl http://database-service:8002/users/keycloak/uuid-from-keycloak
```

### Update User Role
```bash
curl -X PUT http://database-service:8002/users/keycloak/uuid-from-keycloak/role \
  -H "Content-Type: application/json" \
  -d '{"new_role": "editor"}'
```

### Update User Profile
```bash
curl -X PUT http://database-service:8002/users/{user_id}/profile \
  -H "Content-Type: application/json" \
  -d '{
    "alerts_enabled": true,
    "alert_threshold_pm10": 60,
    "preferred_language": "ro",
    "notification_email": true
  }'
```

### Log Activity
```bash
curl -X POST http://database-service:8002/activity/log \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user-uuid",
    "activity_type": "login",
    "description": "User logged in via mobile app",
    "ip_address": "192.168.1.100"
  }'
```

## Database Models

### User
- `id` (UUID, PK)
- `keycloak_id` (VARCHAR, unique, indexed)
- `email` (VARCHAR, unique, indexed)
- `username` (VARCHAR)
- `first_name`, `last_name` (VARCHAR)
- `role` (VARCHAR: viewer/editor/admin, indexed)
- `active` (BOOLEAN, indexed)
- `email_verified` (BOOLEAN)
- `created_at`, `updated_at` (TIMESTAMP)
- `last_login` (TIMESTAMP)

### UserProfile
- `id` (UUID, PK)
- `user_id` (UUID, FK → users.id)
- `alerts_enabled` (BOOLEAN)
- `alert_threshold_pm10/pm25/no2` (INTEGER)
- `preferred_language` (VARCHAR)
- `timezone` (VARCHAR)
- `notification_email/push` (BOOLEAN)
- `created_at`, `updated_at` (TIMESTAMP)

### UserActivity
- `id` (UUID, PK)
- `user_id` (UUID, FK → users.id, indexed)
- `activity_type` (VARCHAR, indexed)
- `activity_description` (TEXT)
- `ip_address` (INET)
- `user_agent` (TEXT)
- `created_at` (TIMESTAMP, indexed)

## Configuration

Environment variables (see `.env`):

```bash
# PostgreSQL
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_DB=cityairq
POSTGRES_USER=cityairq_user
POSTGRES_PASSWORD=cityairq_password_2025

# Service
DATABASE_SERVICE_PORT=8002
LOG_LEVEL=INFO
ENVIRONMENT=development
```

## Running Locally

### With Docker Compose
```bash
docker compose -f deploy/docker-compose.dev.yml up database-service
```

### Without Docker
```bash
# Install dependencies
cd microservices/database-service
pip install -r requirements.txt

# Set environment variables
export POSTGRES_HOST=localhost
export POSTGRES_PORT=5432
export POSTGRES_DB=cityairq
export POSTGRES_USER=cityairq_user
export POSTGRES_PASSWORD=cityairq_password_2025

# Run service
python src/database_service.py
```

Access API docs at: http://localhost:8002/docs

## Testing

### Health Check
```bash
curl http://localhost:8002/health
```

**Expected response:**
```json
{
  "status": "healthy",
  "service": "database-service",
  "database": {
    "status": "healthy",
    "database": "cityairq",
    "connection": "ok",
    "users_count": 3
  }
}
```

### Create Test User
```bash
curl -X POST http://localhost:8002/users/create \
  -H "Content-Type: application/json" \
  -d '{
    "keycloak_id": "test-keycloak-id-12345",
    "email": "testuser@example.com",
    "role": "editor"
  }'
```

### Get Statistics
```bash
curl http://localhost:8002/statistics
```

## Integration with Other Services

### User-Profile-Service
Calls Database Service to:
- Create user when Keycloak emits `USER_REGISTERED`
- Update role when Keycloak emits `ROLE_UPDATED`
- Get user permissions for caching

### Client-Message-Handler (Gateway)
Calls Database Service to:
- Validate JWT by getting user via `keycloak_id`
- Check user permissions
- Update last login timestamp

## Database Schema

Schema is automatically created by `config/postgres/init-db.sql` when PostgreSQL container starts.

To manually inspect schema:
```bash
# Connect to PostgreSQL
docker exec -it cityairq-postgres psql -U cityairq_user -d cityairq

# List tables
\dt

# Describe users table
\d users

# View data
SELECT * FROM users;
```

## Connection Pooling

SQLAlchemy connection pool configuration:
- **pool_size**: 10 (permanent connections)
- **max_overflow**: 20 (additional connections on demand)
- **pool_pre_ping**: True (verify connections before use)
- **pool_recycle**: 3600 seconds (recycle after 1 hour)

## Error Handling

All endpoints return consistent error responses:

```json
{
  "detail": "Error message here"
}
```

HTTP status codes:
- `200`: Success
- `201`: Created
- `400`: Bad Request (invalid input)
- `404`: Not Found
- `500`: Internal Server Error
- `503`: Service Unavailable (database down)

## Logging

Logs are written to stdout in format:
```
2025-11-29 18:00:00 - database-service - INFO - Created user: test@example.com (role: viewer)
```

View logs:
```bash
docker compose -f deploy/docker-compose.dev.yml logs -f database-service
```


## Troubleshooting

### Cannot connect to PostgreSQL

**Check if PostgreSQL is running:**
```bash
docker ps | grep postgres
```

**Check PostgreSQL logs:**
```bash
docker compose -f deploy/docker-compose.dev.yml logs postgres
```

**Verify connection from Database Service:**
```bash
docker exec -it cityairq-database-service psql -h postgres -U cityairq_user -d cityairq
```

### User not found after creation

**Check if user exists in database:**
```bash
docker exec -it cityairq-postgres psql -U cityairq_user -d cityairq -c "SELECT * FROM users WHERE email = 'user@example.com';"
```

### Health check fails

**Test manually:**
```bash
curl http://localhost:8002/health
```

**Check if service is running:**
```bash
docker ps | grep database-service
```

## API Documentation

Interactive API documentation available at:
- **Swagger UI**: http://localhost:8002/docs
- **ReDoc**: http://localhost:8002/redoc

## Performance Notes

- All queries use connection pooling (no overhead for new connections)
- Indexes on `keycloak_id`, `email`, `role`, `active` for fast lookups
- `updated_at` automatically updated via database trigger
- User profiles created automatically via database trigger on user insert

## Security

- No direct database access from other services (all via HTTP API)
- Connection credentials from environment variables
- SQL injection protection via SQLAlchemy ORM
- Input validation via Pydantic models
