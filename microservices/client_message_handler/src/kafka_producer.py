"""
Kafka Producer for Gateway Service
Wraps common.KafkaPublisher with gateway-specific logic
"""
import logging
import sys
from uuid import uuid4
from datetime import datetime

# Add common to path
sys.path.insert(0, '/app/common')

from common import KafkaPublisher, UserEventMessage, EventType
from config import get_settings

logger = logging.getLogger(__name__)

class GatewayKafkaProducer:
    """
    Gateway's Kafka Producer

    Provides high-level methods for publishing user events
    """

    def __init__(self):
        settings = get_settings()

        try:
            self.publisher = KafkaPublisher(
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                client_id=settings.SERVICE_NAME
            )
            self.topic = settings.KAFKA_USER_TOPIC
            logger.info(f"GatewayKafkaProducer initialized: topic={self.topic}")
        except Exception as e:
            logger.error(f"Failed to initialize Kafka producer: {e}")
            raise

    def publish_user_event(
        self,
        event_type: EventType,
        keycloak_id: str,
        email: str = None,
        username: str = None,
        first_name: str = None,
        last_name: str = None,
        role: str = None,
        email_verified: bool = None,
        ip_address: str = None,
        user_agent: str = None,
        metadata: dict = None
    ) -> str:
        """
        Publish a user event to user_topic

        Args:
            event_type: Type of event (USER_REGISTERED, USER_LOGIN, etc.)
            keycloak_id: Keycloak user ID
            email: User email
            username: Username
            first_name: First name
            last_name: Last name
            role: User role (viewer/editor/admin)
            email_verified: Email verification status
            ip_address: Client IP
            user_agent: Client user agent
            metadata: Additional metadata

        Returns:
            event_id: UUID of the published event
        """
        event_id = str(uuid4())

        try:
            message = UserEventMessage(
                event_type=event_type,
                event_id=event_id,
                timestamp=datetime.utcnow(),
                keycloak_id=keycloak_id,
                email=email,
                username=username,
                first_name=first_name,
                last_name=last_name,
                role=role,
                email_verified=email_verified,
                ip_address=ip_address,
                user_agent=user_agent,
                metadata=metadata or {}
            )

            # Publish to Kafka
            self.publisher.publish_message(
                topic_name=self.topic,
                message_data=message,
                key=keycloak_id  # Use keycloak_id as key for partitioning
            )

            logger.info(
                f"Published event: {event_type.value} for user {keycloak_id} "
                f"(event_id={event_id})"
            )

            return event_id

        except Exception as e:
            logger.error(f"Failed to publish user event: {e}")
            raise

    def publish_user_registered(
        self,
        keycloak_id: str,
        email: str,
        username: str = None,
        first_name: str = None,
        last_name: str = None,
        role: str = "viewer",
        email_verified: bool = False,
        ip_address: str = None,
        user_agent: str = None
    ) -> str:
        """Convenience method for USER_REGISTERED event"""
        return self.publish_user_event(
            event_type=EventType.USER_REGISTERED,
            keycloak_id=keycloak_id,
            email=email,
            username=username,
            first_name=first_name,
            last_name=last_name,
            role=role,
            email_verified=email_verified,
            ip_address=ip_address,
            user_agent=user_agent
        )

    def publish_user_login(
        self,
        keycloak_id: str,
        ip_address: str = None,
        user_agent: str = None
    ) -> str:
        """Convenience method for USER_LOGIN event"""
        return self.publish_user_event(
            event_type=EventType.USER_LOGIN,
            keycloak_id=keycloak_id,
            ip_address=ip_address,
            user_agent=user_agent
        )

    def publish_user_logout(
        self,
        keycloak_id: str,
        ip_address: str = None,
        user_agent: str = None
    ) -> str:
        """Convenience method for USER_LOGOUT event"""
        return self.publish_user_event(
            event_type=EventType.USER_LOGOUT,
            keycloak_id=keycloak_id,
            ip_address=ip_address,
            user_agent=user_agent
        )

    def publish_role_updated(
        self,
        keycloak_id: str,
        role: str,
        ip_address: str = None,
        user_agent: str = None
    ) -> str:
        """Convenience method for ROLE_UPDATED event"""
        return self.publish_user_event(
            event_type=EventType.ROLE_UPDATED,
            keycloak_id=keycloak_id,
            role=role,
            ip_address=ip_address,
            user_agent=user_agent
        )

    def publish_profile_updated(
        self,
        keycloak_id: str,
        email: str = None,
        username: str = None,
        first_name: str = None,
        last_name: str = None,
        ip_address: str = None,
        user_agent: str = None
    ) -> str:
        """Convenience method for PROFILE_UPDATED event"""
        return self.publish_user_event(
            event_type=EventType.PROFILE_UPDATED,
            keycloak_id=keycloak_id,
            email=email,
            username=username,
            first_name=first_name,
            last_name=last_name,
            ip_address=ip_address,
            user_agent=user_agent
        )

    def close(self):
        """Close the Kafka producer"""
        if self.publisher:
            self.publisher.close()
            logger.info("GatewayKafkaProducer closed")


# Singleton instance
_producer_instance = None

def get_kafka_producer() -> GatewayKafkaProducer:
    """Get or create singleton Kafka producer instance"""
    global _producer_instance
    if _producer_instance is None:
        _producer_instance = GatewayKafkaProducer()
    return _producer_instance
