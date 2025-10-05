"""
Configuration settings for Agentic Research System
"""

import os
from typing import Dict, Any
from pydantic import BaseSettings


class Settings(BaseSettings):
    """
    Application settings and configuration.
    """
    
    # API Keys
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    
    # Database Configuration
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./research_system.db")
    
    # Vector Database Configuration
    chroma_host: str = os.getenv("CHROMA_HOST", "localhost")
    chroma_port: int = int(os.getenv("CHROMA_PORT", "8000"))
    
    # Redis Configuration
    redis_host: str = os.getenv("REDIS_HOST", "localhost")
    redis_port: int = int(os.getenv("REDIS_PORT", "6379"))
    redis_db: int = int(os.getenv("REDIS_DB", "0"))
    
    # API Configuration
    api_host: str = os.getenv("API_HOST", "0.0.0.0")
    api_port: int = int(os.getenv("API_PORT", "8000"))
    api_workers: int = int(os.getenv("API_WORKERS", "4"))
    
    # Research Configuration
    max_concurrent_tasks: int = int(os.getenv("MAX_CONCURRENT_TASKS", "10"))
    max_sources_per_task: int = int(os.getenv("MAX_SOURCES_PER_TASK", "50"))
    research_timeout: int = int(os.getenv("RESEARCH_TIMEOUT", "300"))
    
    # Quality Control
    min_quality_score: float = float(os.getenv("MIN_QUALITY_SCORE", "0.7"))
    max_retries: int = int(os.getenv("MAX_RETRIES", "3"))
    
    # Logging
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    log_file: str = os.getenv("LOG_FILE", "logs/research_system.log")
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get application settings."""
    return settings


def get_database_config() -> Dict[str, Any]:
    """Get database configuration."""
    return {
        "url": settings.database_url,
        "echo": settings.log_level == "DEBUG"
    }


def get_redis_config() -> Dict[str, Any]:
    """Get Redis configuration."""
    return {
        "host": settings.redis_host,
        "port": settings.redis_port,
        "db": settings.redis_db
    }


def get_api_config() -> Dict[str, Any]:
    """Get API configuration."""
    return {
        "host": settings.api_host,
        "port": settings.api_port,
        "workers": settings.api_workers
    }
