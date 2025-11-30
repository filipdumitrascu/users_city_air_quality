"""
SQLAlchemy ORM Models for CityAirQ Database
"""
from sqlalchemy import (
    Column, String, Boolean, Integer, DateTime, Text, 
    ForeignKey, CheckConstraint, func
)
from sqlalchemy.dialects.postgresql import UUID, INET
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime

Base = declarative_base()


class User(Base):
    """User model - synchronized with Keycloak"""
    __tablename__ = 'users'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    keycloak_id = Column(String(255), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(255))
    first_name = Column(String(100))
    last_name = Column(String(100))
    role = Column(String(50), nullable=False, default='viewer', index=True)
    active = Column(Boolean, default=True, index=True)
    email_verified = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    last_login = Column(DateTime(timezone=True))
    
    # Relationships
    profile = relationship("UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    activities = relationship("UserActivity", back_populates="user", cascade="all, delete-orphan")
    
    # Constraints
    __table_args__ = (
        CheckConstraint(
            "role IN ('viewer', 'editor', 'admin')", 
            name='valid_role'
        ),
    )
    
    def __repr__(self):
        return f"<User(email='{self.email}', role='{self.role}')>"
    
    def to_dict(self):
        """Convert model to dictionary"""
        return {
            'id': str(self.id),
            'keycloak_id': self.keycloak_id,
            'email': self.email,
            'username': self.username,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'role': self.role,
            'active': self.active,
            'email_verified': self.email_verified,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None
        }


class UserProfile(Base):
    """User profile settings and preferences"""
    __tablename__ = 'user_profiles'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), unique=True, nullable=False)
    
    # Alert settings
    alerts_enabled = Column(Boolean, default=True)
    alert_threshold_pm10 = Column(Integer, default=50)
    alert_threshold_pm25 = Column(Integer, default=25)
    alert_threshold_no2 = Column(Integer, default=40)
    
    # Preferences
    preferred_language = Column(String(10), default='en')
    timezone = Column(String(50), default='Europe/Bucharest')
    notification_email = Column(Boolean, default=True)
    notification_push = Column(Boolean, default=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="profile")
    
    def __repr__(self):
        return f"<UserProfile(user_id='{self.user_id}', alerts_enabled={self.alerts_enabled})>"
    
    def to_dict(self):
        """Convert model to dictionary"""
        return {
            'id': str(self.id),
            'user_id': str(self.user_id),
            'alerts_enabled': self.alerts_enabled,
            'alert_threshold_pm10': self.alert_threshold_pm10,
            'alert_threshold_pm25': self.alert_threshold_pm25,
            'alert_threshold_no2': self.alert_threshold_no2,
            'preferred_language': self.preferred_language,
            'timezone': self.timezone,
            'notification_email': self.notification_email,
            'notification_push': self.notification_push,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class UserActivity(Base):
    """User activity log for auditing"""
    __tablename__ = 'user_activity'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    activity_type = Column(String(50), nullable=False, index=True)
    activity_description = Column(Text)
    ip_address = Column(INET)
    user_agent = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Relationships
    user = relationship("User", back_populates="activities")
    
    # Constraints
    __table_args__ = (
        CheckConstraint(
            "activity_type IN ('login', 'logout', 'register', 'role_change', 'profile_update', 'data_submission', 'data_query')",
            name='valid_activity_type'
        ),
    )
    
    def __repr__(self):
        return f"<UserActivity(user_id='{self.user_id}', type='{self.activity_type}')>"
    
    def to_dict(self):
        """Convert model to dictionary"""
        return {
            'id': str(self.id),
            'user_id': str(self.user_id),
            'activity_type': self.activity_type,
            'activity_description': self.activity_description,
            'ip_address': str(self.ip_address) if self.ip_address else None,
            'user_agent': self.user_agent,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
