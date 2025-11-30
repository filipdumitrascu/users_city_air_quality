# PostgreSQL Configuration for CityAirQ

This directory contains the PostgreSQL initialization scripts and configuration for the CityAirQ user management database.

## Overview

PostgreSQL is used to store:
- User accounts (synchronized with Keycloak)
- User profiles and preferences
- User activity logs
- System metadata

## Database Schema

The database is automatically initialized with the following tables:

### Tables

1. **users** - User accounts
   - Primary user information from Keycloak
   - Roles: viewer, editor, admin
   - Active/inactive status (soft delete)

2. **user_profiles** - User preferences
   - Alert thresholds per pollutant
   - Language and timezone preferences
   - Notification settings

3. **user_activity** - Activity logs
   - Login/logout tracking
   - Role changes
   - Profile updates
   - Data submissions/queries

### Views

- **user_details** - Combined user + profile information
- **active_users_by_role** - Statistics per role

### Functions

- **upsert_user_from_keycloak()** - Create or update user from Keycloak data
- **log_user_activity()** - Log user activity with metadata

### Triggers

- **update_updated_at** - Auto-update timestamps
- **create_user_profile_on_user_insert** - Auto-create profile when user is created

## Initialization

The schema is automatically created when the PostgreSQL container starts:

1. Container reads `init-db.sql` from `/docker-entrypoint-initdb.d/`
2. Creates database `cityairq`
3. Creates tables, indexes, triggers, views, functions
4. Inserts demo data (3 test users)

## Demo Data

Pre-populated users (for testing):

| Email | Role | Password (in Keycloak) |
|-------|------|------------------------|
| admin@cityairq.com | admin | admin123 |
| editor@cityairq.com | editor | test123 |
| viewer@cityairq.com | viewer | test123 |

**Note:** `keycloak_id` values are placeholders and will be updated when users first authenticate.

## Connection Details

### From Docker Network
```
Host: postgres
Port: 5432
Database: cityairq
User: cityairq_user
Password: cityairq_password_2025
```

### From Localhost
```
Host: localhost
Port: 5432
Database: cityairq
User: cityairq_user
Password: cityairq_password_2025
```

## Connecting to Database

### Using psql (inside container)
```bash
docker exec -it cityairq-postgres psql -U cityairq_user -d cityairq
```

### Using psql (from host)
```bash
psql -h localhost -p 5432 -U cityairq_user -d cityairq
```

### Using Database Service API
```bash
# Health check (verifies connection)
curl http://localhost:8002/health

# Get all users
curl http://localhost:8002/users
```

## Common Queries

### View all users
```sql
SELECT id, email, role, active, created_at 
FROM users 
ORDER BY created_at DESC;
```

### View user with profile
```sql
SELECT * FROM user_details WHERE email = 'editor@cityairq.com';
```

### Count users by role
```sql
SELECT * FROM active_users_by_role;
```

### View recent activity
```sql
SELECT 
    u.email,
    ua.activity_type,
    ua.activity_description,
    ua.created_at
FROM user_activity ua
JOIN users u ON ua.user_id = u.id
ORDER BY ua.created_at DESC
LIMIT 20;
```

### Find users with alerts enabled
```sql
SELECT u.email, up.alerts_enabled, up.alert_threshold_pm10
FROM users u
JOIN user_profiles up ON u.id = up.user_id
WHERE up.alerts_enabled = TRUE;
```

## Database Maintenance

### Backup Database
```bash
docker exec cityairq-postgres pg_dump -U cityairq_user cityairq > backup.sql
```

### Restore Database
```bash
cat backup.sql | docker exec -i cityairq-postgres psql -U cityairq_user -d cityairq
```

### Reset Database (WARNING: Deletes all data)
```bash
# Stop services
docker compose -f deploy/docker-compose.dev.yml down

# Remove volume
docker volume rm deploy_postgres-data

# Restart (will re-initialize from init-db.sql)
docker compose -f deploy/docker-compose.dev.yml up postgres
```

## Performance

### Indexes
Indexes are created on frequently queried columns:
- `users.keycloak_id` (JWT validation)
- `users.email` (user lookups)
- `users.role` (filtering by role)
- `users.active` (active users only)
- `user_activity.user_id, created_at` (activity history)

### Connection Pooling
Database Service maintains a connection pool:
- 10 permanent connections
- 20 overflow connections (on demand)
- Total: 30 concurrent connections maximum

## Monitoring

### Check active connections
```sql
SELECT count(*) 
FROM pg_stat_activity 
WHERE datname = 'cityairq';
```

### View slow queries
```sql
SELECT 
    pid,
    now() - pg_stat_activity.query_start AS duration,
    query
FROM pg_stat_activity
WHERE state = 'active' 
  AND now() - pg_stat_activity.query_start > interval '1 second';
```

### Database size
```sql
SELECT pg_size_pretty(pg_database_size('cityairq'));
```

### Table sizes
```sql
SELECT 
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
```

## Security

### User Permissions
The `cityairq_user` has:
- All privileges on all tables
- Execute permissions on all functions
- Access only to `cityairq` database (not `postgres` or other databases)

### Password Management
**Change default password in production!**

Update in:
1. `.env` file: `POSTGRES_PASSWORD=new_secure_password`
2. Restart PostgreSQL container

## Troubleshooting

### Cannot connect to database

**Symptoms:**
```
psql: could not connect to server: Connection refused
```

**Solution:**
```bash
# Check if container is running
docker ps | grep postgres

# Check logs
docker compose -f deploy/docker-compose.dev.yml logs postgres

# Restart container
docker compose -f deploy/docker-compose.dev.yml restart postgres
```

### Schema not initialized

**Symptoms:**
```
ERROR: relation "users" does not exist
```

**Solution:**
```bash
# Remove volume and restart (will re-run init-db.sql)
docker compose -f deploy/docker-compose.dev.yml down -v
docker compose -f deploy/docker-compose.dev.yml up postgres
```

### Too many connections

**Symptoms:**
```
FATAL: sorry, too many clients already
```

**Solution:**
```bash
# Check active connections
docker exec -it cityairq-postgres psql -U cityairq_user -d cityairq -c "SELECT count(*) FROM pg_stat_activity;"

# Increase max_connections (add to docker-compose.yml)
command: postgres -c max_connections=200
```

### Disk space full

**Symptoms:**
```
ERROR: could not extend file: No space left on device
```

**Solution:**
```bash
# Check volume size
docker system df -v

# Clean old data
docker volume prune

# Vacuum database
docker exec -it cityairq-postgres psql -U cityairq_user -d cityairq -c "VACUUM FULL;"
```

## Configuration Files

- **init-db.sql** - Schema initialization script (run once on first startup)
- Located in: `config/postgres/init-db.sql`
- Mounted to: `/docker-entrypoint-initdb.d/init-db.sql` in container

## Docker Compose Configuration

```yaml
postgres:
  image: postgres:16-alpine
  environment:
    POSTGRES_DB: cityairq
    POSTGRES_USER: cityairq_user
    POSTGRES_PASSWORD: cityairq_password_2025
  volumes:
    - postgres-data:/var/lib/postgresql/data
    - ../config/postgres/init-db.sql:/docker-entrypoint-initdb.d/init-db.sql:ro
  ports:
    - "5432:5432"
```

## References

- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [SQLAlchemy ORM](https://docs.sqlalchemy.org/)
- [FastAPI + PostgreSQL](https://fastapi.tiangolo.com/tutorial/sql-databases/)
