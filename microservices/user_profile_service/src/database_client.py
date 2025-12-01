"""
HTTP Client for Database Service
Handles all database operations via REST API
"""
import httpx
import logging
from typing import Optional, Dict, Any

from config import get_settings

logger = logging.getLogger(__name__)


class DatabaseClient:
    """
    HTTP client for Database Service API
    
    Provides methods for all database operations needed by User-Profile-Service
    """
    
    def __init__(self):
        self.settings = get_settings()
        self.base_url = self.settings.DATABASE_SERVICE_URL
        self.timeout = 30.0  # seconds
        
        logger.info(f"DatabaseClient initialized: {self.base_url}")
    
    async def create_user(
        self,
        keycloak_id: str,
        email: str,
        username: str = None,
        first_name: str = None,
        last_name: str = None,
        role: str = "viewer",
        email_verified: bool = False
    ) -> Optional[Dict[str, Any]]:
        """
        Create a new user in database
        
        Args:
            keycloak_id: Keycloak user ID
            email: User email
            username: Username
            first_name: First name
            last_name: Last name
            role: User role (viewer/editor/admin)
            email_verified: Email verification status
            
        Returns:
            User data dict if successful, None otherwise
        """
        url = f"{self.base_url}/users/create"
        
        payload = {
            "keycloak_id": keycloak_id,
            "email": email,
            "username": username,
            "first_name": first_name,
            "last_name": last_name,
            "role": role,
            "email_verified": email_verified
        }
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(url, json=payload)
                response.raise_for_status()
                
                user_data = response.json()
                logger.info(f"User created: {keycloak_id}")
                return user_data
                
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error creating user: {e.response.status_code} - {e.response.text}")
            return None
        except Exception as e:
            logger.error(f"Error creating user: {e}")
            return None
    
    async def update_user_last_login(
        self,
        keycloak_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Update user's last login timestamp
        
        Args:
            keycloak_id: Keycloak user ID
            
        Returns:
            User data dict if successful, None otherwise
        """
        url = f"{self.base_url}/users/keycloak/{keycloak_id}/last-login"
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.put(url)
                response.raise_for_status()
                
                user_data = response.json()
                logger.info(f"Last login updated for user: {keycloak_id}")
                return user_data
                
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error updating last login: {e.response.status_code} - {e.response.text}")
            return None
        except Exception as e:
            logger.error(f"Error updating last login: {e}")
            return None
    
    async def update_user_role(
        self,
        keycloak_id: str,
        new_role: str
    ) -> Optional[Dict[str, Any]]:
        """
        Update user's role
        
        Args:
            keycloak_id: Keycloak user ID
            new_role: New role (viewer/editor/admin)
            
        Returns:
            User data dict if successful, None otherwise
        """
        url = f"{self.base_url}/users/keycloak/{keycloak_id}/role"
        
        payload = {"new_role": new_role}
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.put(url, json=payload)
                response.raise_for_status()
                
                user_data = response.json()
                logger.info(f"Role updated for user {keycloak_id}: {new_role}")
                return user_data
                
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error updating role: {e.response.status_code} - {e.response.text}")
            return None
        except Exception as e:
            logger.error(f"Error updating role: {e}")
            return None
    
    async def get_user_by_keycloak_id(
        self,
        keycloak_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get user by Keycloak ID
        
        Args:
            keycloak_id: Keycloak user ID
            
        Returns:
            User data dict if found, None otherwise
        """
        url = f"{self.base_url}/users/keycloak/{keycloak_id}"
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url)
                
                if response.status_code == 404:
                    logger.debug(f"User not found: {keycloak_id}")
                    return None
                
                response.raise_for_status()
                return response.json()
                
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error getting user: {e.response.status_code} - {e.response.text}")
            return None
        except Exception as e:
            logger.error(f"Error getting user: {e}")
            return None
    
    async def log_activity(
        self,
        user_id: str,
        activity_type: str,
        activity_description: str,
        ip_address: str = None,
        user_agent: str = None
    ) -> bool:
        """
        Log user activity
        
        Args:
            user_id: User UUID (not keycloak_id)
            activity_type: Type of activity
            activity_description: Description
            ip_address: Client IP
            user_agent: Client user agent
            
        Returns:
            True if successful, False otherwise
        """
        url = f"{self.base_url}/activity/log"
        
        payload = {
            "user_id": user_id,
            "activity_type": activity_type,
            "activity_description": activity_description,
            "ip_address": ip_address,
            "user_agent": user_agent
        }
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(url, json=payload)
                response.raise_for_status()
                
                logger.debug(f"Activity logged: {activity_type} for user {user_id}")
                return True
                
        except Exception as e:
            logger.error(f"Error logging activity: {e}")
            return False


# Singleton instance
_client_instance = None

def get_database_client() -> DatabaseClient:
    """Get or create singleton DatabaseClient instance"""
    global _client_instance
    if _client_instance is None:
        _client_instance = DatabaseClient()
    return _client_instance
