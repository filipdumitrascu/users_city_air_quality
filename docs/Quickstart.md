# CityAirQ - Quick Start Guide

Complete setup guide for running CityAirQ locally with Docker.

---

## Prerequisites

- Docker installed and running
- Docker Compose installed (version 1.29+)
- At least 4GB RAM available
- Ports available: 8080 (Keycloak), 5432 (PostgreSQL), 8002 (Database Service)

**Check versions:**
```bash
docker --version
docker compose --version
```

---

## Initial Setup

### 1. Clone and Configure

```bash
# Clone repository
git clone git@github.com:filipdumitrascu/city_air_quality_with_users.git
cd city_air_quality_with_users

# Copy environment variables
cp .env.example .env

# Review and update .env if needed
nano .env
```

---

## Step 1: Keycloak (Authentication & Authorization)

### Start Keycloak

```bash
docker compose -f deploy/docker-compose.dev.yml up keycloak
```

**Wait for:**
```
cityairq-keycloak | Admin console listening on http://0.0.0.0:8080/admin
```

First startup takes 30-60 seconds.

### Access Keycloak Admin Console

Open browser: http://localhost:8080/admin/master/console/

**Login:**
- Username: `admin`
- Password: `admin`

### Verify Realm Import

1. Top-left corner: Click realm dropdown
2. Verify `cityairq` realm is listed
3. Navigate to: **Manage → Users**
4. Click **View all users**

**You should see 3 users:**
- admin@cityairq.com (role: admin)
- editor@cityairq.com (role: editor)
- viewer@cityairq.com (role: viewer)

### Test Authentication

```bash
# Get access token for editor user
curl -X POST http://localhost:8080/realms/cityairq/protocol/openid-connect/token \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "client_id=cityairq-client" \
  -d "username=editor@cityairq.com" \
  -d "password=test123" \
  -d "grant_type=password"
```

**Expected Response:**
```json
{
  "access_token": "eyJhbGciOiJSUzI1NiIsInR5cCI...",
  "expires_in": 3600,
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI...",
  "token_type": "Bearer"
}
```

### Decode JWT Token

1. Copy the `access_token` from response
2. Go to https://jwt.io
3. Paste token in left panel
4. Verify in decoded payload:
   - `email`: "editor@cityairq.com"
   - `roles`: ["editor"]
   - `iss`: "http://localhost:8080/realms/cityairq"

**Keycloak is working!**



---

## Step 2: PostgreSQL + Database Service

### Start PostgreSQL and Database Service

Open a **new terminal** (keep Keycloak running):

```bash
cd city_air_quality_with_users

# Start PostgreSQL and Database Service
docker compose -f deploy/docker-compose.dev.yml up postgres database-service
```

**Wait for:**
```
cityairq-postgres          | database system is ready to accept connections
cityairq-database-service  | INFO:     Application startup complete.
```

### Test 1: Health Check

```bash
curl http://localhost:8002/health
```

**Expected Response:**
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

**Database Service connected to PostgreSQL!**

### Test 2: Get All Users

```bash
curl http://localhost:8002/users
```

**Expected Response:**
```json
{
  "status": "success",
  "count": 3,
  "users": [
    {
      "id": "...",
      "email": "admin@cityairq.com",
      "role": "admin",
      "active": true
    },
    ...
  ]
}
```

**Schema initialized with demo users!**

### Test 3: Create New User

```bash
curl -X POST http://localhost:8002/users/create \
  -H "Content-Type: application/json" \
  -d '{
    "keycloak_id": "test-uuid-12345",
    "email": "testuser@cityairq.com",
    "username": "testuser",
    "first_name": "Test",
    "last_name": "User",
    "role": "viewer",
    "email_verified": true
  }'
```

**Expected Response:**
```json
{
  "status": "success",
  "message": "User created successfully",
  "user": {
    "id": "...",
    "email": "testuser@cityairq.com",
    "role": "viewer",
    ...
  }
}
```

**Database writes working!**

### Test 4: Update User Role

```bash
curl -X PUT http://localhost:8002/users/keycloak/test-uuid-12345/role \
  -H "Content-Type: application/json" \
  -d '{"new_role": "editor"}'
```

**Expected Response:**
```json
{
  "status": "success",
  "message": "User role updated to editor",
  "user": {
    "role": "editor",
    ...
  }
}
```

**Database updates working!**

### Test 5: Get User Statistics

```bash
curl http://localhost:8002/statistics
```

**Expected Response:**
```json
{
  "status": "success",
  "statistics": {
    "total_users": 4,
    "active_users": 4,
    "users_by_role": {
      "viewer": 2,
      "editor": 2,
      "admin": 1
    }
  }
}
```

**Complex queries working!**

### Test 6: Interactive API Documentation

Open browser: http://localhost:8002/docs

You should see **Swagger UI** with all endpoints.

Try executing requests directly from the browser!

### Test 7: Connect to PostgreSQL Directly

```bash
docker exec -it cityairq-postgres psql -U cityairq_user -d cityairq
```

**Inside psql:**
```sql
-- View all tables
\dt

-- View users
SELECT email, role, active FROM users;

-- View user profiles
SELECT * FROM user_profiles LIMIT 5;

-- Exit
\q
```

**Direct database access working!**

---

## Step 3: [TODO] Kafka (Message Queue)

Coming soon...

---

## Step 4: [TODO] Redis (Cache)

Coming soon...

---

## Step 5: [TODO] User Profile Service

Coming soon...

---

## Step 6: [TODO] Client Message Handler (Gateway)

Coming soon...

---

## Step 7: [TODO] React Client

Coming soon...

---

## Step 8: [TODO] Docker Swarm Deployment

Coming soon...

---

## Running All Services Together

Once all services are configured:

```bash
# Start everything
docker compose -f deploy/docker-compose.dev.yml up

# Or in background
docker compose -f deploy/docker-compose.dev.yml up -d

# View logs
docker compose -f deploy/docker-compose.dev.yml logs -f

# Stop everything
docker compose -f deploy/docker-compose.dev.yml down

# Stop and remove all data (reset)
docker compose -f deploy/docker-compose.dev.yml down -v
```

---

## Verify All Services

### Check Running Containers

```bash
docker ps
```

**You should see:**
- cityairq-keycloak
- cityairq-postgres
- cityairq-database-service

### Health Checks

```bash
# Keycloak
curl http://localhost:8080/health/ready

# Database Service
curl http://localhost:8002/health

# PostgreSQL
docker exec cityairq-postgres pg_isready -U cityairq_user
```

---

## Common Issues

### Port Already in Use

**Symptoms:**
```
bind: address already in use
```

**Solution:**
```bash
# Find what's using the port
sudo lsof -i :8080  # Or :5432, :8002

# Kill the process or change port in docker-compose.yml
```

### Container Won't Start

**Solution:**
```bash
# View logs
docker compose -f deploy/docker-compose.dev.yml logs <service-name>

# Restart service
docker compose -f deploy/docker-compose.dev.yml restart <service-name>

# Rebuild if code changed
docker compose -f deploy/docker-compose.dev.yml up --build <service-name>
```

### Database Schema Not Initialized

**Solution:**
```bash
# Remove volumes and restart
docker compose -f deploy/docker-compose.dev.yml down -v
docker compose -f deploy/docker-compose.dev.yml up postgres
```

### Keycloak Realm Not Imported

**Solution:**
```bash
# Check if realm-export.json exists
ls -la config/keycloak/realm-export.json

# Remove Keycloak data and restart
docker compose -f deploy/docker-compose.dev.yml down -v
docker compose -f deploy/docker-compose.dev.yml up keycloak
```

---

## Development Workflow

### Making Changes to Database Service

```bash
# 1. Edit code in microservices/database-service/src/

# 2. Rebuild and restart
docker compose -f deploy/docker-compose.dev.yml up --build database-service

# 3. View logs
docker compose -f deploy/docker-compose.dev.yml logs -f database-service
```

### Adding New Database Migrations

```bash
# 1. Connect to database
docker exec -it cityairq-postgres psql -U cityairq_user -d cityairq

# 2. Run SQL commands
ALTER TABLE users ADD COLUMN new_field VARCHAR(255);

# 3. Update models.py in database-service
# 4. Rebuild service
```

### Testing Changes

```bash
# Run health checks
curl http://localhost:8002/health

# Test specific endpoint
curl http://localhost:8002/users

# Check logs for errors
docker compose -f deploy/docker-compose.dev.yml logs --tail=50 database-service
```

---

## Useful Commands

### Docker Compose

```bash
# Start specific service
docker compose -f deploy/docker-compose.dev.yml up <service>

# Stop specific service
docker compose -f deploy/docker-compose.dev.yml stop <service>

# Restart service
docker compose -f deploy/docker-compose.dev.yml restart <service>

# View logs for specific service
docker compose -f deploy/docker-compose.dev.yml logs -f <service>

# Execute command in running container
docker compose -f deploy/docker-compose.dev.yml exec <service> <command>

# Remove all containers and volumes
docker compose -f deploy/docker-compose.dev.yml down -v
```

### Docker

```bash
# List running containers
docker ps

# List all containers (including stopped)
docker ps -a

# View container logs
docker logs <container-name>

# Execute command in container
docker exec -it <container-name> <command>

# Remove stopped containers
docker container prune

# Remove unused images
docker image prune

# Remove unused volumes
docker volume prune
```

---

## Accessing Services

| Service | URL | Credentials |
|---------|-----|-------------|
| Keycloak Admin | http://localhost:8080 | admin / admin |
| Database Service API | http://localhost:8002 | - |
| Database Service Docs | http://localhost:8002/docs | - |
| PostgreSQL | localhost:5432 | cityairq_user / cityairq_password_2025 |

---

## Environment Variables

All configuration is in `.env` file (copied from `.env.example`).

**Key variables:**
```bash
# Keycloak
KEYCLOAK_ADMIN=admin
KEYCLOAK_ADMIN_PASSWORD=admin

# PostgreSQL
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_DB=cityairq
POSTGRES_USER=cityairq_user
POSTGRES_PASSWORD=cityairq_password_2025

# General
ENVIRONMENT=development
LOG_LEVEL=INFO
```

---

## Getting Help

- Check service logs: `docker-compose logs <service-name>`
- Review service README: `microservices/<service-name>/README.md`
- Check configuration: `config/<component>/README.md`
- Test health endpoints: `curl http://localhost:<port>/health`

---
