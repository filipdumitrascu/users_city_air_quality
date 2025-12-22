"""
JWT Authentication Middleware

Validates JWT tokens from Keycloak and enforces role-based access control.
Public key is cached in Redis for performance.
"""
from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from jose import jwt, JWTError
import httpx
import redis
import logging
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

# Redis client for caching Keycloak public key
redis_client = None


def init_redis(host: str, port: int, password: str):
    """Initialize Redis client"""
    global redis_client
    try:
        redis_client = redis.Redis(
            host=host,
            port=port,
            password=password,
            decode_responses=True,
            socket_connect_timeout=5
        )
        # Test connection
        redis_client.ping()
        logger.info("Redis connected for JWT caching")
    except Exception as e:
        logger.warning(f"Redis connection failed, JWT validation will be slower: {e}")
        redis_client = None


async def get_keycloak_public_key(keycloak_url: str, realm: str) -> str:
    """
    Get Keycloak public key (cached in Redis for 1 hour)
    
    Args:
        keycloak_url: Keycloak base URL
        realm: Realm name
    
    Returns:
        PEM-formatted public key
    """
    cache_key = f"keycloak:public_key:{realm}"
    
    # Try Redis cache first
    if redis_client:
        try:
            cached_key = redis_client.get(cache_key)
            if cached_key:
                logger.debug("Using cached Keycloak public key")
                return cached_key
        except Exception as e:
            logger.warning(f"Redis get failed: {e}")
    
    # Fetch from Keycloak
    try:
        realm_url = f"{keycloak_url}/realms/{realm}"
        logger.info(f"Fetching Keycloak public key from: {realm_url}")
        
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(realm_url)
            response.raise_for_status()
            realm_data = response.json()
            
            public_key = realm_data.get('public_key')
            if not public_key:
                raise ValueError("Public key not found in realm data")
            
            # Format as PEM
            pem_key = f"-----BEGIN PUBLIC KEY-----\n{public_key}\n-----END PUBLIC KEY-----"
            
            # Cache for 1 hour
            if redis_client:
                try:
                    redis_client.setex(cache_key, 3600, pem_key)
                    logger.info("Cached Keycloak public key in Redis")
                except Exception as e:
                    logger.warning(f"Redis set failed: {e}")
            
            return pem_key
            
    except Exception as e:
        logger.error(f"Failed to fetch Keycloak public key: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Cannot fetch authentication configuration: {str(e)}"
        )


async def verify_jwt_token(
    token: str,
    keycloak_url: str,
    realm: str,
    client_id: str
) -> Dict[str, Any]:
    """
    Verify JWT token signature and claims
    
    Args:
        token: JWT token string
        keycloak_url: Keycloak base URL
        realm: Realm name
        client_id: Expected audience (client ID)
    
    Returns:
        Decoded token payload with user info
    
    Raises:
        HTTPException: If token is invalid
    """
    try:
        # Get public key
        public_key = await get_keycloak_public_key(keycloak_url, realm)
        
        # Decode and verify token
        payload = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            audience=client_id,
            options={
                "verify_signature": True,
                "verify_exp": True,
                "verify_aud": True
            }
        )
        
        logger.debug(f"Token verified for user: {payload.get('sub')}")
        return payload
        
    except jwt.ExpiredSignatureError:
        logger.warning("Token expired")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired"
        )
    except jwt.JWTClaimsError as e:
        logger.warning(f"Invalid token claims: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token claims: {str(e)}"
        )
    except JWTError as e:
        logger.warning(f"Token validation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Unexpected error during token validation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication error"
        )


def extract_user_context(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract user context from JWT payload
    
    Args:
        payload: Decoded JWT payload
    
    Returns:
        User context dictionary
    """
    # Extract realm roles
    realm_access = payload.get("realm_access", {})
    roles = realm_access.get("roles", [])
    
    # Determine primary role (admin > editor > viewer)
    primary_role = "viewer"  # default
    if "admin" in roles:
        primary_role = "admin"
    elif "editor" in roles:
        primary_role = "editor"
    
    return {
        "sub": payload.get("sub"),  # Keycloak user ID
        "email": payload.get("email"),
        "email_verified": payload.get("email_verified", False),
        "name": payload.get("name"),
        "preferred_username": payload.get("preferred_username"),
        "given_name": payload.get("given_name"),
        "family_name": payload.get("family_name"),
        "roles": roles,
        "primary_role": primary_role,
        "exp": payload.get("exp"),
        "iat": payload.get("iat")
    }


class JWTAuthMiddleware:
    """
    FastAPI middleware for JWT authentication
    
    Validates JWT tokens and adds user context to request.state
    """
    
    def __init__(
        self,
        keycloak_url: str,
        realm: str,
        client_id: str,
        public_endpoints: list = None
    ):
        """
        Initialize JWT auth middleware
        
        Args:
            keycloak_url: Keycloak base URL
            realm: Realm name
            client_id: Client ID for audience validation
            public_endpoints: List of paths that don't require auth
        """
        self.keycloak_url = keycloak_url
        self.realm = realm
        self.client_id = client_id
        self.public_endpoints = public_endpoints or [
            "/",
            "/health",
            "/docs",
            "/redoc",
            "/openapi.json"
        ]
        logger.info(f"JWT Auth initialized - Realm: {realm}, Client: {client_id}")
    
    async def __call__(self, request: Request, call_next):
        """Process request with JWT validation"""
        
        # Skip authentication for public endpoints
        if request.url.path in self.public_endpoints:
            return await call_next(request)
        
        # Extract Authorization header
        auth_header = request.headers.get("Authorization")
        if not auth_header:
            logger.warning(f"Missing Authorization header: {request.url.path}")
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Missing Authorization header"}
            )
        
        # Validate Bearer format
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            logger.warning("Invalid Authorization header format")
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Invalid Authorization header format. Use: Bearer <token>"}
            )
        
        token = parts[1]
        
        # Verify token
        try:
            payload = await verify_jwt_token(
                token=token,
                keycloak_url=self.keycloak_url,
                realm=self.realm,
                client_id=self.client_id
            )
            
            # Extract user context
            user_context = extract_user_context(payload)
            
            # Add to request state
            request.state.user = user_context
            request.state.authenticated = True
            
            logger.debug(f"Authenticated: {user_context.get('email')} as {user_context.get('primary_role')}")
            
            # Continue to endpoint
            return await call_next(request)
            
        except HTTPException as e:
            return JSONResponse(
                status_code=e.status_code,
                content={"detail": e.detail}
            )
        except Exception as e:
            logger.error(f"Unexpected auth error: {e}")
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={"detail": "Authentication error"}
            )


def require_role(required_role: str):
    """
    Dependency for role-based access control
    
    Usage:
        @app.delete("/users/{id}", dependencies=[Depends(require_role("admin"))])
        async def delete_user(id: str):
            ...
    
    Args:
        required_role: Required role (viewer, editor, admin)
    
    Returns:
        Dependency function
    """
    async def role_checker(request: Request):
        if not hasattr(request.state, 'user'):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Not authenticated"
            )
        
        user = request.state.user
        user_roles = user.get("roles", [])
        
        # Admin has access to everything
        if "admin" in user_roles:
            return user
        
        # Check specific role
        if required_role not in user_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required role: {required_role}"
            )
        
        return user
    
    return role_checker


def require_admin(request: Request):
    """Convenience dependency for admin-only endpoints"""
    return require_role("admin")(request)


def require_editor(request: Request):
    """Convenience dependency for editor+ endpoints"""
    return require_role("editor")(request)
