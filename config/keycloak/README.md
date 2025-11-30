#  Keycloak Setup
This guide will help you start Keycloak and verify authentication is working.
Keycloak provides SSO authentication with role-based access control.

What Keycloak Does:
Authentication: OAuth 2.0 / OpenID Connect
Roles: viewer, editor, admin
JWT Tokens: Signed with RS256, contain user roles

---

## Prerequisites

- Docker installed and running
- Docker Compose installed (version 1.29+)

Check versions:
```bash
docker --version
docker compose --version
```
---

## 1. Start Keycloak
### Navigate to project directory
```bash
cd city_air_quality_with_users
```

### Start Keycloak container
```bash
docker compose -f deploy/docker-compose.dev.yml up -d keycloak
```

**Expected output**:
```
cityairq-keycloak | Keycloak 23.0 (powered by Quarkus 3.2.9.Final)
cityairq-keycloak | Running in development mode. DO NOT use this configuration in production.
cityairq-keycloak | Admin console listening on http://0.0.0.0:8080/admin
```
**Wait 30-60 seconds** for Keycloak to fully start.

---


## 2. Access Keycloak
### Open Admin Console

In your browser, navigate to:
```
http://localhost:8080/admin/master/console/
```

### Login with admin credentials
- **Username**: `admin`
- **Password**: `admin`

---



## 3. Verify Realm Import
### Check if cityairq realm exists

1. After logging in, look at the **top-left corner** (realm dropdown)
2. You should see: **Master** ▼
3. Click the dropdown
4. You should see: **cityairq** realm listed

**If you see `cityairq`**: Realm imported successfully! Continue to step 4.

**If you DON'T see `cityairq`**: Follow manual import instructions below.

---


## 4. Verify Users

1. Make sure **cityairq** realm is selected (top-left dropdown)
2. Navigate to: **Manage** → **Users** (left sidebar)
3. Click **View all users** button

### You should see 3 test users:

| Email | Role | Password |
|-------|------|----------|
| admin@cityairq.com | admin | admin123 |
| editor@cityairq.com | editor | test123 |
| viewer@cityairq.com | viewer | test123 |

---


## 5. Test Authentication
### Test with cURL

Open a new terminal (keep Keycloak running) and execute:

```bash
curl -X POST http://localhost:8080/realms/cityairq/protocol/openid-connect/token \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "client_id=cityairq-client" \
  -d "username=editor@cityairq.com" \
  -d "password=test123" \
  -d "grant_type=password"
```

### Expected Response

You should see JSON with an `access_token`:

```json
{
  "access_token": "eyJhbGciOiJSUzI1NiIsInR5cCIgOiAiSldUIiwia2lkIiA6ICI...",
  "expires_in": 3600,
  "refresh_expires_in": 1800,
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCIgOiAiSldUIiwia2lkIiA6ICI...",
  "token_type": "Bearer"
}
```

## 6. Decode JWT Token
### Copy the access_token value

From the response above, copy the long string after `"access_token": "`

### Decode at jwt.io

1. Go to [https://jwt.io](https://jwt.io)
2. Paste your token in the left panel
3. In the **Decoded** section (right panel), you should see:

```json
{
  "exp": 1234567890,
  "iat": 1234564290,
  "jti": "...",
  "iss": "http://localhost:8080/realms/cityairq",
  "sub": "...",
  "email": "editor@cityairq.com",
  "email_verified": true,
  "name": "Editor Cyclist",
  "preferred_username": "editor@cityairq.com",
  "given_name": "Editor",
  "family_name": "Cyclist",
  "roles": [
    "editor",
    "default-roles-cityairq"
  ]
}
```

### Key things to verify:
- `email`: Should be `editor@cityairq.com`
- `roles`: Should contain `["editor"]`
- `iss`: Should be `http://localhost:8080/realms/cityairq`
---



## 7. Stop Keycloak (when done testing)

Press `Ctrl+C` in the terminal where Keycloak is running, then:

```bash
docker compose -f deploy/docker-compose.dev.yml down
```

To **remove data** (reset to fresh state):
```bash
docker compose -f deploy/docker-compose.dev.yml down -v
```
---



## Troubleshooting

### Problem: Realm not imported
**Symptoms**: `cityairq` realm doesn't appear in dropdown

**Solution**:
1. Stop Keycloak: `Ctrl+C`
2. Remove volumes: `docker-compose -f deploy/docker-compose.dev.yml down -v`
3. Check if file exists:
   ```bash
   ls -la config/keycloak/realm-export.json
   ```
4. Restart: `docker-compose -f deploy/docker-compose.dev.yml up keycloak`


### Problem: Cannot access http://localhost:8080
**Symptoms**: "Connection refused" or "Unable to connect"

**Solution**:
1. Check if container is running:
   ```bash
   docker ps | grep keycloak
   ```
2. Check logs:
   ```bash
   docker-compose -f deploy/docker-compose.dev.yml logs keycloak
   ```
3. Wait longer (Keycloak can take 60+ seconds on first startup)

### Problem: cURL test fails with 401 Unauthorized

**Symptoms**: 
```json
{"error":"invalid_grant","error_description":"Invalid user credentials"}
```

**Solution**:
1. Verify you selected `cityairq` realm (not `master`)
2. Check username/password are correct
3. Verify user exists in Admin Console → Users

---


## Useful Commands

```bash
# Start Keycloak
docker compose -f deploy/docker-compose.dev.yml up keycloak

# Start in background
docker compose -f deploy/docker-compose.dev.yml up -d keycloak

# View logs
docker compose -f deploy/docker-compose.dev.yml logs -f keycloak

# Stop Keycloak
docker compose -f deploy/docker-compose.dev.yml down

# Reset everything (removes all data)
docker compose -f deploy/docker-compose.dev.yml down -v
```

## Useful Endpoints

| Endpoint | Purpose |
|----------|---------|
| `/realms/cityairq` | Realm metadata |
| `/realms/cityairq/protocol/openid-connect/token` | Get tokens |
| `/realms/cityairq/protocol/openid-connect/certs` | Public keys |
| `/realms/cityairq/account` | User account page |
