"""
Message schemas for Kafka topics
Uses Pydantic for validation and serialization
"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, Dict, Any
from datetime import datetime
from enum import Enum


class EventType(str, Enum):
    """
    Types of user events that can be published to user_topic
    """
    USER_REGISTERED = "USER_REGISTERED"
    USER_LOGIN = "USER_LOGIN"
    USER_LOGOUT = "USER_LOGOUT"
    ROLE_UPDATED = "ROLE_UPDATED"
    PROFILE_UPDATED = "PROFILE_UPDATED"
    PASSWORD_CHANGED = "PASSWORD_CHANGED"
    EMAIL_VERIFIED = "EMAIL_VERIFIED"
    USER_DEACTIVATED = "USER_DEACTIVATED"


class UserEventMessage(BaseModel):
    """
    Schema for messages published to user_topic
    
    This message format is used for all user-related events
    flowing from Gateway to User-Profile-Service via Kafka
    """
    # Event metadata
    event_type: EventType
    event_id: str = Field(description="Unique event identifier (UUID)")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    # User identification (from Keycloak)
    keycloak_id: str = Field(description="Keycloak user ID")
    
    # User data (optional, depends on event type)
    email: Optional[EmailStr] = None
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    role: Optional[str] = None  # viewer, editor, admin
    email_verified: Optional[bool] = None
    
    # Additional context
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)
    
    class Config:
        json_schema_extra = {
            "example": {
                "event_type": "USER_REGISTERED",
                "event_id": "550e8400-e29b-41d4-a716-446655440000",
                "timestamp": "2025-11-30T22:00:00Z",
                "keycloak_id": "keycloak-uuid-123",
                "email": "user@cityairq.com",
                "username": "user123",
                "first_name": "John",
                "last_name": "Doe",
                "role": "viewer",
                "email_verified": True,
                "ip_address": "192.168.1.100",
                "user_agent": "Mozilla/5.0",
                "metadata": {}
            }
        }


class AirQualityDataMessage(BaseModel):
    """
    Schema for air quality data messages (pentru M3 - ingest_topic)
    
    Prepared for future use but not used in M2
    """
    sensor_id: str
    timestamp: datetime
    location: Dict[str, float]  # {"lat": 44.4268, "lon": 26.1025}
    pollutants: Dict[str, float]  # {"pm10": 45.2, "pm25": 23.1, ...}
    meteorology: Optional[Dict[str, float]] = None  # {"temp": 25.5, "humidity": 60}
    
    class Config:
        json_schema_extra = {
            "example": {
                "sensor_id": "sensor-001",
                "timestamp": "2025-11-30T22:00:00Z",
                "location": {"lat": 44.4268, "lon": 26.1025},
                "pollutants": {
                    "pm10": 45.2,
                    "pm25": 23.1,
                    "no2": 38.5,
                    "so2": 15.3,
                    "o3": 85.0
                },
                "meteorology": {
                    "temperature": 25.5,
                    "humidity": 60,
                    "pressure": 1013
                }
            }
        }
