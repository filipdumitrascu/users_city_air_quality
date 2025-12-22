"""
Configuration for Data Provider Service
"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Service configuration
    SERVICE_NAME: str = "data-provider-service"
    SERVICE_PORT: int = 8004
    
    # QuestDB configuration
    QUESTDB_HOST: str = "questdb"
    QUESTDB_PORT: int = 8812  # PostgreSQL wire protocol port
    
    # Kafka configuration
    KAFKA_BOOTSTRAP_SERVERS: str = "kafka:29092"
    KAFKA_SENSOR_TOPIC: str = "sensor_data_topic"
    KAFKA_CONSUMER_GROUP: str = "data-provider-group"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    # Environment
    ENVIRONMENT: str = "development"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
