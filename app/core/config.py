"""
Application configuration - Environment-aware settings
"""

import os
from typing import Optional
from functools import lru_cache
from pydantic_settings import BaseSettings
from pydantic import Field, validator


class Settings(BaseSettings):
    """Application settings from environment variables"""

    # App
    app_name: str = "GitHub MCP Server Platform"
    app_version: str = "1.0.0"
    debug: bool = Field(default=False, env="DEBUG")
    environment: str = Field(default="development", env="ENVIRONMENT")

    # Server
    api_host: str = Field(default="0.0.0.0", env="API_HOST")
    api_port: int = Field(default=3000, env="API_PORT")

    # Database
    database_url: str = Field(default="postgresql://postgres:postgres@localhost:5432/gitmcp_db", env="DATABASE_URL")
    database_echo: bool = Field(default=False, env="DATABASE_ECHO")

    # Redis/Cache
    redis_url: str = Field(default="redis://localhost:6379/0", env="REDIS_URL")
    session_ttl_seconds: int = Field(default=1800, env="SESSION_TTL_SECONDS")  # 30 min
    max_session_duration_seconds: int = Field(default=28800, env="MAX_SESSION_DURATION_SECONDS")  # 8 hours

    # API Keys
    api_key_prefix: str = "gitmcp_"
    api_key_length: int = 32

    # Container Management
    container_image: str = Field(default="gitmcp/mcp-server:latest", env="CONTAINER_IMAGE")
    container_memory_mb: int = Field(default=512, env="CONTAINER_MEMORY_MB")
    container_cpu_millicores: int = Field(default=500, env="CONTAINER_CPU_MILLICORES")
    deployment_type: str = Field(default="docker", env="DEPLOYMENT_TYPE")  # docker, aks, container-instance

    # GitHub
    github_api_timeout: int = Field(default=10, env="GITHUB_API_TIMEOUT")

    # ngrok (for dev)
    ngrok_enabled: bool = Field(default=False, env="NGROK_ENABLED")
    ngrok_auth_token: Optional[str] = Field(default=None, env="NGROK_AUTH_TOKEN")

    # Azure
    azure_subscription_id: Optional[str] = Field(default=None, env="AZURE_SUBSCRIPTION_ID")
    azure_resource_group: Optional[str] = Field(default=None, env="AZURE_RESOURCE_GROUP")
    azure_container_registry: Optional[str] = Field(default=None, env="AZURE_CONTAINER_REGISTRY")
    azure_storage_account: Optional[str] = Field(default=None, env="AZURE_STORAGE_ACCOUNT")
    azure_cache_connection: Optional[str] = Field(default=None, env="AZURE_CACHE_CONNECTION")

    # Monitoring
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    enable_application_insights: bool = Field(default=False, env="ENABLE_APPLICATION_INSIGHTS")
    app_insights_connection_string: Optional[str] = Field(default=None, env="APP_INSIGHTS_CONNECTION_STRING")

    # Cleanup & Cost
    inactivity_cleanup_interval_seconds: int = Field(default=300, env="INACTIVITY_CLEANUP_INTERVAL_SECONDS")  # 5 min
    max_duration_cleanup_interval_seconds: int = Field(default=1800, env="MAX_DURATION_CLEANUP_INTERVAL_SECONDS")  # 30 min
    stale_session_retention_days: int = Field(default=7, env="STALE_SESSION_RETENTION_DAYS")

    # Limits
    max_concurrent_sessions_per_user: int = Field(default=10, env="MAX_CONCURRENT_SESSIONS_PER_USER")
    max_container_instances: int = Field(default=100, env="MAX_CONTAINER_INSTANCES")
    rate_limit_requests_per_minute: int = Field(default=100, env="RATE_LIMIT_REQUESTS_PER_MINUTE")

    # Secrets (should come from Azure Key Vault in production)
    secret_key: str = Field(default="dev-secret-key-change-in-production", env="SECRET_KEY")
    github_token: Optional[str] = Field(default=None, env="GITHUB_TOKEN")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

    @validator("database_url")
    def validate_database_url(cls, v):
        if not v.startswith(("postgresql://", "postgres://")):
            raise ValueError("DATABASE_URL must start with postgresql:// or postgres://")
        return v

    @validator("redis_url")
    def validate_redis_url(cls, v):
        if not v.startswith("redis://"):
            raise ValueError("REDIS_URL must start with redis://")
        return v


@lru_cache()
def get_settings() -> Settings:
    """Get application settings (cached)"""
    return Settings()


# For convenience
settings = get_settings()
