# CityAirQ - Quick Setup Guide

Get CityAirQ running in 5 minutes.

---

## Prerequisites

- Docker + Docker Compose installed
- 4GB RAM available
- Ports free: 8080, 5432, 8002

---

## Quick Start

```bash
# 1. Clone and enter project
cd city_air_quality_with_users

# 2. Create .env (if not exists)
cp .env.example .env

# 3. Start everything
chmod +x scripts/*.sh
./scripts/start.sh
```

**Wait 60 seconds** for services to initialize.

---

## Access Services

| Service | URL | Credentials |
|---------|-----|-------------|
| Keycloak Admin | http://localhost:8080 | admin / admin |
| Database API | http://localhost:8002/docs | - |
| PostgreSQL | localhost:5432 | cityairq_user / cityairq_password_2025 |

---

## Common Commands

```bash
# Start all services
./scripts/start.sh

# Stop all services
./scripts/stop.sh

# Reset all data (WARNING: deletes everything)
./scripts/reset.sh

# View logs
docker compose -f deploy/docker-compose.dev.yml logs -f

# View specific service logs
docker compose -f deploy/docker-compose.dev.yml logs -f database-service
```

---

## Troubleshooting

**Services won't start?**
```bash
# Check what's using ports
sudo lsof -i :8080
sudo lsof -i :5432
sudo lsof -i :8002

# Reset everything
./scripts/reset.sh
./scripts/start.sh
```

**Tests failing?**
```bash
# Check service logs
docker compose -f deploy/docker-compose.dev.yml logs keycloak
docker compose -f deploy/docker-compose.dev.yml logs postgres
docker compose -f deploy/docker-compose.dev.yml logs database-service
```
