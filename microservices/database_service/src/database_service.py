"""
Database Service - FastAPI Application with Redis Caching
Provides HTTP endpoints for database operations with caching layer
"""
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
import logging
import sys

from .config import get_settings
from .models import User, UserProfile, UserActivity
from .postgres_client import get_postgres_client
from .cache import init_cache, get_cache, cache_result, invalidate_cache

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stdout
)
logger = logging.getLogger(__name__)

# Get settings
settings = get_settings()
logger.info(f"Starting Database Service: {settings}")

# Initialize FastAPI app
app = FastAPI(
    title="CityAirQ Database Service",
    description="Centralized database access service with Redis caching",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Get database client
db_client = get_postgres_client()


# ==================== PYDANTIC MODELS ====================

class UserCreate(BaseModel):
    """Request model for creating a user"""
    keycloak_id: str = Field(..., description="Keycloak user UUID")
    email: EmailStr = Field(..., description="User email address")
    username: Optional[str] = Field(None, description="Username")
    first_name: Optional[str] = Field(None, description="First name")
    last_name: Optional[str] = Field(None, description="Last name")
    role: str = Field("viewer", description="User role: viewer, editor, or admin")
    email_verified: bool = Field(False, description="Email verification status")


class UserRoleUpdate(BaseModel):
    """Request model for updating user role"""
    new_role: str = Field(..., description="New role: viewer, editor, or admin")


class UserProfileUpdate(BaseModel):
    """Request model for updating user profile"""
    alerts_enabled: Optional[bool] = None
    alert_threshold_pm10: Optional[int] = None
    alert_threshold_pm25: Optional[int] = None
    alert_threshold_no2: Optional[int] = None
    preferred_language: Optional[str] = None
    timezone: Optional[str] = None
    notification_email: Optional[bool] = None
    notification_push: Optional[bool] = None


class UserActivityCreate(BaseModel):
    """Request model for logging user activity"""
    user_id: str = Field(..., description="User UUID")
    activity_type: str = Field(..., description="Activity type")
    description: Optional[str] = Field(None, description="Activity description")
    ip_address: Optional[str] = Field(None, description="IP address")
    user_agent: Optional[str] = Field(None, description="User agent string")


# ==================== HEALTH CHECK ====================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    db_health = db_client.health_check()
    
    if db_health["status"] == "healthy":
        return {
            "status": "healthy",
            "service": settings.SERVICE_NAME,
            "database": db_health
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "status": "unhealthy",
                "service": settings.SERVICE_NAME,
                "database": db_health
            }
        )


# ==================== USER ENDPOINTS ====================

@app.post("/users/create", status_code=status.HTTP_201_CREATED)
async def create_user(user_data: UserCreate):
    """
    Create a new user
    Called by User-Profile-Service when Keycloak emits USER_REGISTERED event
    Invalidates user cache after creation.
    """
    try:
        user = db_client.create_user(
            keycloak_id=user_data.keycloak_id,
            email=user_data.email,
            username=user_data.username,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            role=user_data.role,
            email_verified=user_data.email_verified
        )

        user_dict = {
            "id": str(user.id),
            "keycloak_id": user.keycloak_id,
            "email": user.email,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "role": user.role,
            "active": user.active,
            "email_verified": user.email_verified,
            "created_at": user.created_at.isoformat(),
            "updated_at": user.updated_at.isoformat(),
            "last_login": user.last_login.isoformat() if user.last_login else None
        }
        
        # Invalidate cache
        invalidate_cache("users:*", "statistics:*")
        logger.info(f"Cache invalidated after user creation: {user.keycloak_id}")

        return {
            "status": "success",
            "message": "User created successfully",
            "user": user_dict
        }

    except Exception as e:
        logger.error(f"Error creating user: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create user: {str(e)}"
        )


@app.get("/users/keycloak/{keycloak_id}")
async def get_user_by_keycloak_id(keycloak_id: str):
    """
    Get user by Keycloak ID
    Used by Gateway to validate JWT tokens and get user info
    """
    user = db_client.get_user_by_keycloak_id(keycloak_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with keycloak_id {keycloak_id} not found"
        )
    
    return {
        "status": "success",
        "user": user.to_dict()
    }


@app.get("/users/email/{email}")
async def get_user_by_email(email: str):
    """Get user by email address"""
    user = db_client.get_user_by_email(email)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with email {email} not found"
        )
    
    return {
        "status": "success",
        "user": user.to_dict()
    }


@app.get("/users/{user_id}")
async def get_user_by_id(user_id: str):
    """Get user by UUID"""
    user = db_client.get_user_by_id(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {user_id} not found"
        )
    
    return {
        "status": "success",
        "user": user.to_dict()
    }


@app.put("/users/keycloak/{keycloak_id}/role")
async def update_user_role(keycloak_id: str, role_update: UserRoleUpdate):
    """
    Update user role
    Called by User-Profile-Service when Keycloak emits ROLE_UPDATED event
    """
    if role_update.new_role not in ["viewer", "editor", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid role. Must be: viewer, editor, or admin"
        )
    
    user = db_client.update_user_role(keycloak_id, role_update.new_role)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with keycloak_id {keycloak_id} not found"
        )
    
    return {
        "status": "success",
        "message": f"User role updated to {role_update.new_role}",
        "user": user.to_dict()
    }


@app.put("/users/keycloak/{keycloak_id}/last-login")
async def update_last_login(keycloak_id: str):
    """Update user's last login timestamp"""
    user = db_client.update_user_last_login(keycloak_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with keycloak_id {keycloak_id} not found"
        )
    
    return {
        "status": "success",
        "message": "Last login updated",
        "user": user.to_dict()
    }


@app.delete("/users/keycloak/{keycloak_id}")
async def deactivate_user(keycloak_id: str):
    """
    Deactivate user (soft delete)
    Called when user is deleted from Keycloak
    """
    user = db_client.deactivate_user(keycloak_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with keycloak_id {keycloak_id} not found"
        )
    
    return {
        "status": "success",
        "message": "User deactivated",
        "user": user.to_dict()
    }


@app.get("/users")
@cache_result("users:all", ttl=300)  # Cache for 5 minutes
async def get_all_users(active_only: bool = True):
    """Get all users (optionally filter by active status) - CACHED"""
    users = db_client.get_all_users(active_only=active_only)
    
    return {
        "status": "success",
        "count": len(users),
        "users": [user.to_dict() for user in users],
        "cached": False  # Will be True if served from cache
    }


@app.get("/users/role/{role}")
@cache_result("users:role", ttl=300)  # Cache for 5 minutes
async def get_users_by_role(role: str, active_only: bool = True):
    """Get users by role - CACHED"""
    if role not in ["viewer", "editor", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid role. Must be: viewer, editor, or admin"
        )
    
    users = db_client.get_users_by_role(role, active_only=active_only)
    
    return {
        "status": "success",
        "role": role,
        "count": len(users),
        "users": [user.to_dict() for user in users],
        "cached": False
    }


# ==================== USER PROFILE ENDPOINTS ====================

@app.get("/users/{user_id}/profile")
async def get_user_profile(user_id: str):
    """Get user profile settings"""
    profile = db_client.get_user_profile(user_id)
    
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile for user {user_id} not found"
        )
    
    return {
        "status": "success",
        "profile": profile.to_dict()
    }


@app.put("/users/{user_id}/profile")
async def update_user_profile(user_id: str, profile_data: UserProfileUpdate):
    """Update user profile settings"""
    profile = db_client.update_user_profile(
        user_id=user_id,
        alerts_enabled=profile_data.alerts_enabled,
        alert_threshold_pm10=profile_data.alert_threshold_pm10,
        alert_threshold_pm25=profile_data.alert_threshold_pm25,
        alert_threshold_no2=profile_data.alert_threshold_no2,
        preferred_language=profile_data.preferred_language,
        timezone=profile_data.timezone,
        notification_email=profile_data.notification_email,
        notification_push=profile_data.notification_push
    )
    
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile for user {user_id} not found"
        )
    
    return {
        "status": "success",
        "message": "Profile updated successfully",
        "profile": profile.to_dict()
    }


# ==================== USER ACTIVITY ENDPOINTS ====================

@app.post("/activity/log", status_code=status.HTTP_201_CREATED)
async def log_activity(activity_data: UserActivityCreate):
    """Log user activity"""
    try:
        activity = db_client.log_activity(
            user_id=activity_data.user_id,
            activity_type=activity_data.activity_type,
            description=activity_data.description,
            ip_address=activity_data.ip_address,
            user_agent=activity_data.user_agent
        )
        
        return {
            "status": "success",
            "message": "Activity logged",
            "activity": activity.to_dict()
        }
    except Exception as e:
        logger.error(f"Error logging activity: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to log activity: {str(e)}"
        )


@app.get("/activity/{user_id}")
async def get_user_activities(
    user_id: str,
    activity_type: Optional[str] = None,
    limit: int = 100
):
    """Get user activity history"""
    activities = db_client.get_user_activities(
        user_id=user_id,
        activity_type=activity_type,
        limit=limit
    )
    
    return {
        "status": "success",
        "user_id": user_id,
        "count": len(activities),
        "activities": [activity.to_dict() for activity in activities]
    }


# ==================== STATISTICS ENDPOINTS ====================

@app.get("/statistics")
@cache_result("statistics", ttl=180)  # Cache for 3 minutes
async def get_statistics():
    """Get user statistics - CACHED"""
    stats = db_client.get_user_statistics()
    
    return {
        "status": "success",
        "statistics": stats,
        "cached": False
    }


# ==================== ROOT ENDPOINT ====================

@app.get("/")
async def root():
    """Root endpoint with service information"""
    return {
        "service": settings.SERVICE_NAME,
        "version": "1.0.0",
        "status": "running",
        "environment": settings.ENVIRONMENT,
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "users": "/users",
            "statistics": "/statistics"
        }
    }


# ==================== STARTUP/SHUTDOWN EVENTS ====================

@app.on_event("startup")
async def startup_event():
    """Initialize cache on startup"""
    logger.info("Database Service starting up...")
    try:
        init_cache(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            password=settings.REDIS_PASSWORD
        )
        logger.info("Redis cache initialized successfully")
    except Exception as e:
        logger.warning(f"Redis cache initialization failed (will continue without caching): {e}")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Database Service shutting down...")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=settings.SERVICE_HOST,
        port=settings.SERVICE_PORT,
        log_level=settings.LOG_LEVEL.lower()
    )
