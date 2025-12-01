# PostgreSQL Configuration

PostgreSQL database for CityAirQ user management and profiles.

## Purpose

Stores user authentication data, profiles, and activity logs synchronized from Keycloak via Kafka events.

## Database Schema

### Tables

**users** - Main user table
- id (UUID, primary key)
- keycloak_id (VARCHAR, unique) - Links to Keycloak
- email (VARCHAR, unique)
- username (VARCHAR, unique)
- first_name, last_name (VARCHAR)
- role (VARCHAR) - viewer, editor, admin
- active (BOOLEAN)
- email_verified (BOOLEAN)
- created_at, updated_at (TIMESTAMP)
- last_login (TIMESTAMP)

**user_profiles** - Extended user information
- id (UUID, primary key)
- user_id (UUID, foreign key to users)
- bio (TEXT)
- avatar_url (VARCHAR)
- location (VARCHAR)
- preferences (JSONB)
- created_at, updated_at (TIMESTAMP)

**user_activity** - Activity logging
- id (UUID, primary key)
- user_id (UUID, foreign key to users)
- activity_type (VARCHAR)
- activity_description (TEXT)
- ip_address (VARCHAR)
- user_agent (TEXT)
- created_at (TIMESTAMP)

### Views

**user_details** - Joined view of users + profiles
**active_users_by_role** - Statistics view

### Triggers

**update_updated_at_column** - Auto-updates updated_at on row changes
**create_user_profile** - Auto-creates profile when user is created

## Access

```bash
# Connect to database
docker exec -it cityairq-postgres psql -U cityairq_user -d cityairq

# View connection string
postgresql://cityairq_user:cityairq_password_2025@localhost:5432/cityairq
```

## Commands

### Database Operations

```bash
# List databases
docker exec cityairq-postgres psql -U cityairq_user -l

# List tables
docker exec cityairq-postgres psql -U cityairq_user -d cityairq -c "\dt"

# View table schema
docker exec cityairq-postgres psql -U cityairq_user -d cityairq -c "\d users"

# Query users
docker exec cityairq-postgres psql -U cityairq_user -d cityairq -c "SELECT * FROM users;"
```

### Backup and Restore

```bash
# Backup database
docker exec cityairq-postgres pg_dump -U cityairq_user cityairq > backup.sql

# Restore database
docker exec -i cityairq-postgres psql -U cityairq_user cityairq < backup.sql
```

### Reset Data

```bash
# Truncate all tables
docker exec cityairq-postgres psql -U cityairq_user -d cityairq -c "
TRUNCATE TABLE user_activity CASCADE;
TRUNCATE TABLE user_profiles CASCADE;
TRUNCATE TABLE users CASCADE;
"

# Or use reset script
./scripts/reset.sh
```

## Files

### init-db.sql

Complete database initialization script:
- Creates tables with proper constraints
- Sets up indexes for performance
- Creates views for common queries
- Defines triggers for automation
- Inserts demo data (3 users)

Automatically executed on first container start.

## Configuration

### Environment Variables

```bash
POSTGRES_DB=cityairq
POSTGRES_USER=cityairq_user
POSTGRES_PASSWORD=cityairq_password_2025
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
```

### Connection Pooling

Database Service uses connection pooling:
- Min connections: 5
- Max connections: 20
- Pool recycle: 3600s

## Demo Data

Three pre-configured users synced with Keycloak:

```sql
-- Admin user
INSERT INTO users (keycloak_id, email, username, role) VALUES
('admin-001', 'admin@cityairq.com', 'admin', 'admin');

-- Editor user
INSERT INTO users (keycloak_id, email, username, role) VALUES
('editor-001', 'editor@cityairq.com', 'editor', 'editor');

-- Viewer user
INSERT INTO users (keycloak_id, email, username, role) VALUES
('viewer-001', 'viewer@cityairq.com', 'viewer', 'viewer');
```

## Performance

### Indexes

```sql
CREATE INDEX idx_users_keycloak_id ON users(keycloak_id);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_active ON users(active);
CREATE INDEX idx_user_activity_user_id ON user_activity(user_id);
```

### Query Optimization

Use prepared statements and connection pooling (handled by Database Service).

## Monitoring

### Database Size

```bash
docker exec cityairq-postgres psql -U cityairq_user -d cityairq -c "
SELECT pg_size_pretty(pg_database_size('cityairq'));
"
```

### Table Statistics

```bash
docker exec cityairq-postgres psql -U cityairq_user -d cityairq -c "
SELECT schemaname, tablename, n_live_tup 
FROM pg_stat_user_tables;
"
```

### Active Connections

```bash
docker exec cityairq-postgres psql -U cityairq_user -d cityairq -c "
SELECT count(*) FROM pg_stat_activity 
WHERE datname = 'cityairq';
"
```

## Troubleshooting

### Connection refused

```bash
# Check PostgreSQL is running
docker exec cityairq-postgres pg_isready -U cityairq_user

# View logs
docker logs cityairq-postgres
```

### Schema changes

```bash
# Apply new schema
docker exec -i cityairq-postgres psql -U cityairq_user -d cityairq < new-schema.sql

# Or connect interactively
docker exec -it cityairq-postgres psql -U cityairq_user -d cityairq
```

### Permission errors

```bash
# Grant permissions
docker exec cityairq-postgres psql -U cityairq_user -d cityairq -c "
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO cityairq_user;
"
```

## References

- PostgreSQL Documentation: https://www.postgresql.org/docs/
- SQLAlchemy (used by Database Service): https://www.sqlalchemy.org/
