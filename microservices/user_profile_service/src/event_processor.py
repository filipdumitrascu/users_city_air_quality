"""
Event Processor - Business Logic for User Events
Processes Kafka messages and syncs with Database Service
"""
import logging
import sys
from typing import Dict, Any

sys.path.insert(0, '/app/common')
from common import EventType

from database_client import get_database_client

logger = logging.getLogger(__name__)


class EventProcessor:
    """
    Processes user events from Kafka and syncs with database
    
    Business logic layer between Kafka consumer and Database Service
    """
    
    def __init__(self):
        self.db_client = get_database_client()
        logger.info("EventProcessor initialized")
    
    async def process_event(self, event_data: Dict[str, Any]) -> bool:
        """
        Process a user event based on event_type
        
        Args:
            event_data: Event message from Kafka (dict)
            
        Returns:
            True if processed successfully, False otherwise
        """
        try:
            event_type = event_data.get("event_type")
            
            if not event_type:
                logger.error("Event missing event_type field")
                return False
            
            logger.info(f"Processing event: {event_type}")
            
            # Route to appropriate handler
            if event_type == EventType.USER_REGISTERED.value:
                return await self._handle_user_registered(event_data)
            
            elif event_type == EventType.USER_LOGIN.value:
                return await self._handle_user_login(event_data)
            
            elif event_type == EventType.USER_LOGOUT.value:
                return await self._handle_user_logout(event_data)
            
            elif event_type == EventType.ROLE_UPDATED.value:
                return await self._handle_role_updated(event_data)
            
            elif event_type == EventType.PROFILE_UPDATED.value:
                return await self._handle_profile_updated(event_data)
            
            elif event_type == EventType.PASSWORD_CHANGED.value:
                return await self._handle_password_changed(event_data)
            
            elif event_type == EventType.EMAIL_VERIFIED.value:
                return await self._handle_email_verified(event_data)
            
            elif event_type == EventType.USER_DEACTIVATED.value:
                return await self._handle_user_deactivated(event_data)
            
            else:
                logger.warning(f"Unknown event type: {event_type}")
                return False
                
        except Exception as e:
            logger.error(f"Error processing event: {e}", exc_info=True)
            return False
    
    async def _handle_user_registered(self, event_data: Dict[str, Any]) -> bool:
        """
        Handle USER_REGISTERED event
        Creates new user in database
        """
        keycloak_id = event_data.get("keycloak_id")
        email = event_data.get("email")
        
        if not keycloak_id or not email:
            logger.error("USER_REGISTERED missing required fields")
            return False
        
        # Create user in database
        result = await self.db_client.create_user(
            keycloak_id=keycloak_id,
            email=email,
            username=event_data.get("username"),
            first_name=event_data.get("first_name"),
            last_name=event_data.get("last_name"),
            role=event_data.get("role", "viewer"),
            email_verified=event_data.get("email_verified", False)
        )
        
        if result:
            logger.info(f"User registered in database: {keycloak_id}")
            return True
        else:
            logger.error(f"Failed to register user in database: {keycloak_id}")
            return False
    
    async def _handle_user_login(self, event_data: Dict[str, Any]) -> bool:
        """
        Handle USER_LOGIN event
        Updates last_login timestamp
        """
        keycloak_id = event_data.get("keycloak_id")
        
        if not keycloak_id:
            logger.error("USER_LOGIN missing keycloak_id")
            return False
        
        # Update last login
        result = await self.db_client.update_user_last_login(keycloak_id)
        
        if result:
            logger.info(f"User login recorded: {keycloak_id}")
            return True
        else:
            logger.warning(f"User not found or login update failed: {keycloak_id}")
            return False
    
    async def _handle_user_logout(self, event_data: Dict[str, Any]) -> bool:
        """
        Handle USER_LOGOUT event
        Currently just logs the event (can add logout timestamp in M3)
        """
        keycloak_id = event_data.get("keycloak_id")
        
        if not keycloak_id:
            logger.error("USER_LOGOUT missing keycloak_id")
            return False
        
        logger.info(f"User logout: {keycloak_id}")
        
        # For M3: Can add logout_timestamp to user_activity table
        # For now, just acknowledge the event
        return True
    
    async def _handle_role_updated(self, event_data: Dict[str, Any]) -> bool:
        """
        Handle ROLE_UPDATED event
        Updates user role in database
        """
        keycloak_id = event_data.get("keycloak_id")
        new_role = event_data.get("role")
        
        if not keycloak_id or not new_role:
            logger.error("ROLE_UPDATED missing required fields")
            return False
        
        # Validate role
        if new_role not in ["viewer", "editor", "admin"]:
            logger.error(f"Invalid role: {new_role}")
            return False
        
        # Update role in database
        result = await self.db_client.update_user_role(keycloak_id, new_role)
        
        if result:
            logger.info(f"User role updated: {keycloak_id} → {new_role}")
            return True
        else:
            logger.error(f"Failed to update user role: {keycloak_id}")
            return False
    
    async def _handle_profile_updated(self, event_data: Dict[str, Any]) -> bool:
        """
        Handle PROFILE_UPDATED event
        Currently just logs (full profile update in M3)
        """
        keycloak_id = event_data.get("keycloak_id")
        
        if not keycloak_id:
            logger.error("PROFILE_UPDATED missing keycloak_id")
            return False
        
        logger.info(f"User profile updated: {keycloak_id}")
        
        # For M3: Add endpoint to Database Service for profile updates
        # For now, just acknowledge
        return True
    
    async def _handle_password_changed(self, event_data: Dict[str, Any]) -> bool:
        """
        Handle PASSWORD_CHANGED event
        Logs the event (password stored in Keycloak, not PostgreSQL)
        """
        keycloak_id = event_data.get("keycloak_id")
        
        if not keycloak_id:
            logger.error("PASSWORD_CHANGED missing keycloak_id")
            return False
        
        logger.info(f"User password changed: {keycloak_id}")
        
        # Password is managed by Keycloak, just log the event
        return True
    
    async def _handle_email_verified(self, event_data: Dict[str, Any]) -> bool:
        """
        Handle EMAIL_VERIFIED event
        Updates email_verified status
        """
        keycloak_id = event_data.get("keycloak_id")
        
        if not keycloak_id:
            logger.error("EMAIL_VERIFIED missing keycloak_id")
            return False
        
        logger.info(f"User email verified: {keycloak_id}")
        
        # For M3: Add endpoint to update email_verified field
        # For now, just acknowledge
        return True
    
    async def _handle_user_deactivated(self, event_data: Dict[str, Any]) -> bool:
        """
        Handle USER_DEACTIVATED event
        Soft deletes user (sets active=False)
        """
        keycloak_id = event_data.get("keycloak_id")
        
        if not keycloak_id:
            logger.error("USER_DEACTIVATED missing keycloak_id")
            return False
        
        logger.info(f"User deactivated: {keycloak_id}")
        
        # For M3: Add deactivate endpoint to Database Service
        # For now, just acknowledge
        return True


# Singleton instance
_processor_instance = None

def get_event_processor() -> EventProcessor:
    """Get or create singleton EventProcessor instance"""
    global _processor_instance
    if _processor_instance is None:
        _processor_instance = EventProcessor()
    return _processor_instance
