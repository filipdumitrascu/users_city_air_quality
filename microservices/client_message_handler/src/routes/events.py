"""
Events endpoints - for simulating Keycloak events (M2 testing)

In M3, these will be replaced with real Keycloak webhook integration
"""
from fastapi import APIRouter, HTTPException, status, Request
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
import logging
import sys

sys.path.insert(0, '/app/common')
from common import EventType

from kafka_producer import get_kafka_producer

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/events", tags=["Events"])


# Request models for simulating events

class SimulateUserRegisteredRequest(BaseModel):
    """Request to simulate USER_REGISTERED event"""
    keycloak_id: str = Field(description="Keycloak user ID")
    email: EmailStr = Field(description="User email")
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    role: str = Field(default="viewer", description="User role: viewer, editor, or admin")
    email_verified: bool = Field(default=False)

    class Config:
        json_schema_extra = {
            "example": {
                "keycloak_id": "keycloak-uuid-123",
                "email": "newuser@cityairq.com",
                "username": "newuser",
                "first_name": "New",
                "last_name": "User",
                "role": "viewer",
                "email_verified": True
            }
        }


class SimulateUserLoginRequest(BaseModel):
    """Request to simulate USER_LOGIN event"""
    keycloak_id: str = Field(description="Keycloak user ID")

    class Config:
        json_schema_extra = {
            "example": {
                "keycloak_id": "keycloak-uuid-123"
            }
        }


class SimulateRoleUpdateRequest(BaseModel):
    """Request to simulate ROLE_UPDATED event"""
    keycloak_id: str = Field(description="Keycloak user ID")
    new_role: str = Field(description="New role: viewer, editor, or admin")

    class Config:
        json_schema_extra = {
            "example": {
                "keycloak_id": "keycloak-uuid-123",
                "new_role": "editor"
            }
        }


class SimulateProfileUpdateRequest(BaseModel):
    """Request to simulate PROFILE_UPDATED event"""
    keycloak_id: str = Field(description="Keycloak user ID")
    email: Optional[EmailStr] = None
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None

    class Config:
        json_schema_extra = {
            "example": {
                "keycloak_id": "keycloak-uuid-123",
                "first_name": "Updated",
                "last_name": "Name"
            }
        }


# Endpoints
@router.post("/simulate/user-registered", status_code=status.HTTP_202_ACCEPTED)
async def simulate_user_registered(
    request_data: SimulateUserRegisteredRequest,
    request: Request
):
    """
    Simulate USER_REGISTERED event from Keycloak

    This endpoint is for M2 testing. In M3, real Keycloak webhooks will trigger this.
    """
    try:
        producer = get_kafka_producer()

        event_id = producer.publish_user_registered(
            keycloak_id=request_data.keycloak_id,
            email=request_data.email,
            username=request_data.username,
            first_name=request_data.first_name,
            last_name=request_data.last_name,
            role=request_data.role,
            email_verified=request_data.email_verified,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent")
        )

        return {
            "status": "accepted",
            "message": "USER_REGISTERED event published to Kafka",
            "event_id": event_id,
            "keycloak_id": request_data.keycloak_id
        }

    except Exception as e:
        logger.error(f"Failed to simulate user registered event: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to publish event: {str(e)}"
        )


@router.post("/simulate/user-login", status_code=status.HTTP_202_ACCEPTED)
async def simulate_user_login(
    request_data: SimulateUserLoginRequest,
    request: Request
):
    """
    Simulate USER_LOGIN event from Keycloak

    This endpoint is for M2 testing. In M3, real Keycloak webhooks will trigger this.
    """
    try:
        producer = get_kafka_producer()

        event_id = producer.publish_user_login(
            keycloak_id=request_data.keycloak_id,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent")
        )

        return {
            "status": "accepted",
            "message": "USER_LOGIN event published to Kafka",
            "event_id": event_id,
            "keycloak_id": request_data.keycloak_id
        }

    except Exception as e:
        logger.error(f"Failed to simulate user login event: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to publish event: {str(e)}"
        )


@router.post("/simulate/user-logout", status_code=status.HTTP_202_ACCEPTED)
async def simulate_user_logout(
    request_data: SimulateUserLoginRequest,  # Same as login
    request: Request
):
    """Simulate USER_LOGOUT event from Keycloak"""
    try:
        producer = get_kafka_producer()

        event_id = producer.publish_user_logout(
            keycloak_id=request_data.keycloak_id,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent")
        )

        return {
            "status": "accepted",
            "message": "USER_LOGOUT event published to Kafka",
            "event_id": event_id,
            "keycloak_id": request_data.keycloak_id
        }

    except Exception as e:
        logger.error(f"Failed to simulate user logout event: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to publish event: {str(e)}"
        )


@router.post("/simulate/role-updated", status_code=status.HTTP_202_ACCEPTED)
async def simulate_role_updated(
    request_data: SimulateRoleUpdateRequest,
    request: Request
):
    """Simulate ROLE_UPDATED event from Keycloak"""
    try:
        # Validate role
        if request_data.new_role not in ["viewer", "editor", "admin"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid role. Must be: viewer, editor, or admin"
            )

        producer = get_kafka_producer()

        event_id = producer.publish_role_updated(
            keycloak_id=request_data.keycloak_id,
            role=request_data.new_role,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent")
        )

        return {
            "status": "accepted",
            "message": "ROLE_UPDATED event published to Kafka",
            "event_id": event_id,
            "keycloak_id": request_data.keycloak_id,
            "new_role": request_data.new_role
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to simulate role updated event: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to publish event: {str(e)}"
        )


@router.post("/simulate/profile-updated", status_code=status.HTTP_202_ACCEPTED)
async def simulate_profile_updated(
    request_data: SimulateProfileUpdateRequest,
    request: Request
):
    """Simulate PROFILE_UPDATED event from Keycloak"""
    try:
        producer = get_kafka_producer()
        
        event_id = producer.publish_profile_updated(
            keycloak_id=request_data.keycloak_id,
            email=request_data.email,
            username=request_data.username,
            first_name=request_data.first_name,
            last_name=request_data.last_name,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent")
        )

        return {
            "status": "accepted",
            "message": "PROFILE_UPDATED event published to Kafka",
            "event_id": event_id,
            "keycloak_id": request_data.keycloak_id
        }

    except Exception as e:
        logger.error(f"Failed to simulate profile updated event: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to publish event: {str(e)}"
        )
