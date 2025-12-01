# Keycloak Configuration

Keycloak provides SSO (Single Sign-On) authentication and role-based authorization for CityAirQ.

## Purpose

Centralized identity and access management:
- User authentication with OAuth2/OpenID Connect
- JWT token generation and validation
- Role-based access control (RBAC)
- User session management

## Configuration

### Realm: cityairq

Pre-configured realm with:
- 3 roles: viewer, editor, admin
- 3 demo users (see below)
- Client: cityairq-client (public)
- Backend client: cityairq-backend (confidential)

### Demo Users

| Email | Password | Role | Purpose |
|-------|----------|------|---------|
| admin@cityairq.com | test123 | admin | Full system access |
| editor@cityairq.com | test123 | editor | Data editing rights |
| viewer@cityairq.com | test123 | viewer | Read-only access |

## Access

- Admin Console: http://localhost:8080
- Admin Credentials: admin / admin
- Realm URL: http://localhost:8080/realms/cityairq

## Commands

### View Realm Configuration

```bash
# Access admin console
open http://localhost:8080

# Or export realm configuration
docker exec cityairq-keycloak /opt/keycloak/bin/kc.sh export \
  --dir /tmp --realm cityairq
```

### Test Authentication

```bash
# Get JWT token
curl -X POST http://localhost:8080/realms/cityairq/protocol/openid-connect/token \
  -d "client_id=cityairq-client" \
  -d "username=admin@cityairq.com" \
  -d "password=test123" \
  -d "grant_type=password"
```

### View User List

```bash
# Via Keycloak Admin API
curl -X GET http://localhost:8080/admin/realms/cityairq/users \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"
```

## Files

### realm-export.json

Complete realm configuration including:
- Users and roles
- Clients and scopes
- Authentication flows
- Theme settings

To import this realm:

```bash
docker exec cityairq-keycloak /opt/keycloak/bin/kc.sh import \
  --file /opt/keycloak/data/import/realm-export.json
```

## Integration

### Gateway Service

Gateway validates JWT tokens from Keycloak:

```python
# Token validation (future)
def validate_token(token: str):
    # Verify JWT signature with Keycloak public key
    # Check token expiration
    # Extract user roles
    pass
```

### React Client

React client redirects to Keycloak for login:

```typescript
// Future OAuth2 integration
const loginUrl = 'http://localhost:8080/realms/cityairq/protocol/openid-connect/auth'
```

## Security Notes

### Development

Current setup uses:
- HTTP (not HTTPS)
- Simple passwords
- Dev mode enabled

### Production

Before production deployment:
1. Enable HTTPS
2. Change admin password
3. Use strong user passwords
4. Configure realm for production mode
5. Set up email verification
6. Enable brute force protection
7. Configure session timeouts

## Troubleshooting

### Keycloak won't start

```bash
# Check logs
docker logs cityairq-keycloak

# Verify port 8080 is free
sudo lsof -i :8080
```

### Cannot authenticate

```bash
# Verify realm exists
curl http://localhost:8080/realms/cityairq

# Check user exists in admin console
# Reset password if needed
```

### Token validation fails

```bash
# Get public key from realm
curl http://localhost:8080/realms/cityairq | jq '.public_key'

# Verify token at jwt.io
```

## References

- Keycloak Documentation: https://www.keycloak.org/documentation
- OAuth2 Spec: https://oauth.net/2/
- OpenID Connect: https://openid.net/connect/
