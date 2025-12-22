"""
Configuration management for Database Service
Uses environment variables with defaults
"""
import os
from functools import lru_cache
from typing import Optional


class Settings:
    """Application settings from environment variables"""
    
    # PostgreSQL Configuration
    POSTGRES_HOST: str = os.getenv("POSTGRES_HOST", "postgres")
    POSTGRES_PORT: int = int(os.getenv("POSTGRES_PORT", "5432"))
    POSTGRES_DB: str = os.getenv("POSTGRES_DB", "cityairq")
    POSTGRES_USER: str = os.getenv("POSTGRES_USER", "cityairq_user")
    POSTGRES_PASSWORD: str = os.getenv("POSTGRES_PASSWORD", "cityairq_password_2025")
    
    # Redis Configuration (for caching)
    REDIS_HOST: str = os.getenv("REDIS_HOST", "redis")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_PASSWORD: str = os.getenv("REDIS_PASSWORD", "redis_password_2025")
    
    # Service Configuration
    SERVICE_NAME: str = "database-service"
    SERVICE_PORT: int = int(os.getenv("DATABASE_SERVICE_PORT", "8002"))
    SERVICE_HOST: str = os.getenv("SERVICE_HOST", "0.0.0.0")
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    # Environment
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    
    def __repr__(self):
        return (
            f"<Settings("
            f"postgres={self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}, "
            f"redis={self.REDIS_HOST}:{self.REDIS_PORT}, "
            f"port={self.SERVICE_PORT}, "
            f"env={self.ENVIRONMENT}"
            f")>"
        )


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance
    Using lru_cache ensures we only create one Settings instance
    """
    return Settings()
