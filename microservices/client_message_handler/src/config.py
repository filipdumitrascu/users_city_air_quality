"""
Configuration for Client Message Handler (Gateway)
"""
from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    """Gateway service settings"""

    # Service configuration
    SERVICE_NAME: str = "client-message-handler"
    SERVICE_PORT: int = 8001
    SERVICE_HOST: str = "0.0.0.0"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    # Kafka configuration
    KAFKA_BOOTSTRAP_SERVERS: str = "kafka:29092"
    KAFKA_USER_TOPIC: str = "user_topic"

    # Keycloak configuration
    KEYCLOAK_URL: str = "http://keycloak:8080"
    KEYCLOAK_REALM: str = "cityairq"
    KEYCLOAK_CLIENT_ID: str = "cityairq-client"  # Public client for JWT validation
    KEYCLOAK_CLIENT_SECRET: str = "cityairq-backend-secret-2025"

    # Redis configuration (for JWT caching)
    REDIS_HOST: str = "redis"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = "redis_password_2025"

    # Database Service URL
    DATABASE_SERVICE_URL: str = "http://database-service:8002"

    class Config:
        env_file = ".env"
        case_sensitive = True

    def __repr__(self):
        return (
            f"<Settings(kafka={self.KAFKA_BOOTSTRAP_SERVERS}, "
            f"port={self.SERVICE_PORT}, env={self.ENVIRONMENT})>"
        )


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()
