"""
Configuration for User Profile Service
"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """User Profile Service settings"""

    # Service configuration
    SERVICE_NAME: str = "user-profile-service"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    # Kafka configuration
    KAFKA_BOOTSTRAP_SERVERS: str = "kafka:29092"
    KAFKA_USER_TOPIC: str = "user_topic"
    KAFKA_CONSUMER_GROUP_ID: str = "user-profile-service-group"

    # Database Service URL
    DATABASE_SERVICE_URL: str = "http://database-service:8002"

    # Retry configuration
    MAX_RETRIES: int = 3
    RETRY_DELAY: int = 5  # seconds

    class Config:
        env_file = ".env"
        case_sensitive = True

    def __repr__(self):
        return (
            f"<Settings(kafka={self.KAFKA_BOOTSTRAP_SERVERS}, "
            f"group_id={self.KAFKA_CONSUMER_GROUP_ID}, "
            f"db_service={self.DATABASE_SERVICE_URL})>"
        )


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()
