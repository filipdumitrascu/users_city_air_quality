"""
Configuration for Ingest Service
"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Service configuration
    SERVICE_NAME: str = "ingest-service"
    SERVICE_PORT: int = 8003
    
    # Kafka configuration
    KAFKA_BOOTSTRAP_SERVERS: str = "kafka:29092"
    KAFKA_SENSOR_TOPIC: str = "sensor_data_topic"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    # Environment
    ENVIRONMENT: str = "development"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
