"""
PostgreSQL Database Client
Handles all database operations using SQLAlchemy ORM
"""
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from contextlib import contextmanager
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid

from city_air_quality_with_users.microservices.database_service.src.models import Base, User, UserProfile, UserActivity
from city_air_quality_with_users.microservices.database_service.src.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class PostgreSQLClient:
    """PostgreSQL database client with connection pooling"""
    
    def __init__(self):
        """Initialize database connection with connection pool"""
        self.database_url = (
            f"postgresql://{settings.POSTGRES_USER}:{settings.POSTGRES_PASSWORD}"
            f"@{settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}/{settings.POSTGRES_DB}"
        )
        
        # Create engine with connection pooling
        self.engine = create_engine(
            self.database_url,
            poolclass=QueuePool,
            pool_size=10,  # 10 permanent connections
            max_overflow=20,  # Up to 20 additional connections
            pool_pre_ping=True,  # Verify connections before using
            pool_recycle=3600,  # Recycle connections after 1 hour
            echo=settings.LOG_LEVEL == "DEBUG"  # Log SQL queries in debug mode
        )
        
        # Create session factory
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )
        
        logger.info(f"PostgreSQL client initialized: {settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}/{settings.POSTGRES_DB}")
    
    @contextmanager
    def get_session(self) -> Session:
        """
        Context manager for database sessions
        Automatically commits on success, rolls back on error
        """
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            session.close()
    
    def health_check(self) -> Dict[str, Any]:
        """Check database connectivity"""
        try:
            with self.get_session() as session:
                result = session.execute(text("SELECT 1")).scalar()
                user_count = session.query(User).count()
                
                return {
                    "status": "healthy",
                    "database": settings.POSTGRES_DB,
                    "connection": "ok",
                    "users_count": user_count
                }
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "status": "unhealthy",
                "database": settings.POSTGRES_DB,
                "error": str(e)
            }
    
    # ==================== USER OPERATIONS ====================
    
    def create_user(
        self,
        keycloak_id: str,
        email: str,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        role: str = "viewer",
        email_verified: bool = False
    ) -> User:
        """
        Create new user (called when user registers in Keycloak)
        Profile is created automatically via database trigger
        """
        with self.get_session() as session:
            user = User(
                keycloak_id=keycloak_id,
                email=email,
                username=username,
                first_name=first_name,
                last_name=last_name,
                role=role,
                email_verified=email_verified,
                active=True
            )
            session.add(user)
            session.flush()  # Get the user ID
            
            logger.info(f"Created user: {email} (role: {role})")
            
            # Log activity
            self._log_activity(session, user.id, "register", f"User registered with role: {role}")
            
            return user
    
    def get_user_by_keycloak_id(self, keycloak_id: str) -> Optional[User]:
        """Get user by Keycloak ID (used for JWT validation)"""
        with self.get_session() as session:
            user = session.query(User).filter(User.keycloak_id == keycloak_id).first()
            if user:
                session.expunge(user)  # Detach from session to return safely
            return user
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        with self.get_session() as session:
            user = session.query(User).filter(User.email == email).first()
            if user:
                session.expunge(user)
            return user
    
    def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Get user by UUID"""
        with self.get_session() as session:
            user = session.query(User).filter(User.id == uuid.UUID(user_id)).first()
            if user:
                session.expunge(user)
            return user
    
    def update_user_role(self, keycloak_id: str, new_role: str) -> Optional[User]:
        """Update user role (called when admin changes role in Keycloak)"""
        with self.get_session() as session:
            user = session.query(User).filter(User.keycloak_id == keycloak_id).first()
            if user:
                old_role = user.role
                user.role = new_role
                user.updated_at = datetime.utcnow()
                
                logger.info(f"Updated user {user.email} role: {old_role} -> {new_role}")
                
                # Log activity
                self._log_activity(
                    session, 
                    user.id, 
                    "role_change", 
                    f"Role changed from {old_role} to {new_role}"
                )
                
                session.expunge(user)
            return user
    
    def update_user_last_login(self, keycloak_id: str) -> Optional[User]:
        """Update user's last login timestamp"""
        with self.get_session() as session:
            user = session.query(User).filter(User.keycloak_id == keycloak_id).first()
            if user:
                user.last_login = datetime.utcnow()
                
                # Log activity
                self._log_activity(session, user.id, "login", "User logged in")
                
                session.expunge(user)
            return user
    
    def deactivate_user(self, keycloak_id: str) -> Optional[User]:
        """Deactivate user (soft delete - called when user deleted in Keycloak)"""
        with self.get_session() as session:
            user = session.query(User).filter(User.keycloak_id == keycloak_id).first()
            if user:
                user.active = False
                user.updated_at = datetime.utcnow()
                
                logger.info(f"Deactivated user: {user.email}")
                
                session.expunge(user)
            return user
    
    def get_all_users(self, active_only: bool = True) -> List[User]:
        """Get all users (optionally filter by active status)"""
        with self.get_session() as session:
            query = session.query(User)
            if active_only:
                query = query.filter(User.active == True)
            
            users = query.all()
            for user in users:
                session.expunge(user)
            return users
    
    def get_users_by_role(self, role: str, active_only: bool = True) -> List[User]:
        """Get users by role"""
        with self.get_session() as session:
            query = session.query(User).filter(User.role == role)
            if active_only:
                query = query.filter(User.active == True)
            
            users = query.all()
            for user in users:
                session.expunge(user)
            return users
    
    # ==================== USER PROFILE OPERATIONS ====================
    
    def get_user_profile(self, user_id: str) -> Optional[UserProfile]:
        """Get user profile by user ID"""
        with self.get_session() as session:
            profile = session.query(UserProfile).filter(
                UserProfile.user_id == uuid.UUID(user_id)
            ).first()
            if profile:
                session.expunge(profile)
            return profile
    
    def update_user_profile(
        self,
        user_id: str,
        alerts_enabled: Optional[bool] = None,
        alert_threshold_pm10: Optional[int] = None,
        alert_threshold_pm25: Optional[int] = None,
        alert_threshold_no2: Optional[int] = None,
        preferred_language: Optional[str] = None,
        timezone: Optional[str] = None,
        notification_email: Optional[bool] = None,
        notification_push: Optional[bool] = None
    ) -> Optional[UserProfile]:
        """Update user profile settings"""
        with self.get_session() as session:
            profile = session.query(UserProfile).filter(
                UserProfile.user_id == uuid.UUID(user_id)
            ).first()
            
            if profile:
                # Update only provided fields
                if alerts_enabled is not None:
                    profile.alerts_enabled = alerts_enabled
                if alert_threshold_pm10 is not None:
                    profile.alert_threshold_pm10 = alert_threshold_pm10
                if alert_threshold_pm25 is not None:
                    profile.alert_threshold_pm25 = alert_threshold_pm25
                if alert_threshold_no2 is not None:
                    profile.alert_threshold_no2 = alert_threshold_no2
                if preferred_language is not None:
                    profile.preferred_language = preferred_language
                if timezone is not None:
                    profile.timezone = timezone
                if notification_email is not None:
                    profile.notification_email = notification_email
                if notification_push is not None:
                    profile.notification_push = notification_push
                
                profile.updated_at = datetime.utcnow()
                
                logger.info(f"Updated profile for user: {user_id}")
                
                # Log activity
                self._log_activity(session, uuid.UUID(user_id), "profile_update", "User profile updated")
                
                session.expunge(profile)
            return profile
    
    # ==================== USER ACTIVITY OPERATIONS ====================
    
    def _log_activity(
        self,
        session: Session,
        user_id: uuid.UUID,
        activity_type: str,
        description: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> UserActivity:
        """Internal method to log user activity (reuses existing session)"""
        activity = UserActivity(
            user_id=user_id,
            activity_type=activity_type,
            activity_description=description,
            ip_address=ip_address,
            user_agent=user_agent
        )
        session.add(activity)
        return activity
    
    def log_activity(
        self,
        user_id: str,
        activity_type: str,
        description: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> UserActivity:
        """Public method to log user activity (creates new session)"""
        with self.get_session() as session:
            activity = self._log_activity(
                session,
                uuid.UUID(user_id),
                activity_type,
                description,
                ip_address,
                user_agent
            )
            session.expunge(activity)
            return activity
    
    def get_user_activities(
        self,
        user_id: str,
        activity_type: Optional[str] = None,
        limit: int = 100
    ) -> List[UserActivity]:
        """Get user activity history"""
        with self.get_session() as session:
            query = session.query(UserActivity).filter(
                UserActivity.user_id == uuid.UUID(user_id)
            )
            
            if activity_type:
                query = query.filter(UserActivity.activity_type == activity_type)
            
            activities = query.order_by(UserActivity.created_at.desc()).limit(limit).all()
            
            for activity in activities:
                session.expunge(activity)
            return activities
    
    # ==================== STATISTICS ====================
    
    def get_user_statistics(self) -> Dict[str, Any]:
        """Get user statistics"""
        with self.get_session() as session:
            total_users = session.query(User).count()
            active_users = session.query(User).filter(User.active == True).count()
            
            # Count by role
            viewers = session.query(User).filter(
                User.role == 'viewer', User.active == True
            ).count()
            editors = session.query(User).filter(
                User.role == 'editor', User.active == True
            ).count()
            admins = session.query(User).filter(
                User.role == 'admin', User.active == True
            ).count()
            
            return {
                "total_users": total_users,
                "active_users": active_users,
                "inactive_users": total_users - active_users,
                "users_by_role": {
                    "viewer": viewers,
                    "editor": editors,
                    "admin": admins
                }
            }


# Singleton instance
_postgres_client: Optional[PostgreSQLClient] = None


def get_postgres_client() -> PostgreSQLClient:
    """Get or create PostgreSQL client singleton"""
    global _postgres_client
    if _postgres_client is None:
        _postgres_client = PostgreSQLClient()
    return _postgres_client
