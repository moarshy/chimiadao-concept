"""Configuration management using Pydantic Settings."""

from pydantic_settings import BaseSettings
from pydantic import validator
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings with environment-based configuration."""

    # Application settings
    app_name: str = "ChimiaDAO FastAPI Backend"
    app_version: str = "0.1.0"
    environment: str = "development"
    debug: bool = True

    # Server settings
    host: str = "0.0.0.0"
    port: int = 8000
    reload: bool = True

    # Database settings
    database_url: str = "postgresql://chimia:chimia@localhost:5432/chimiadao_dev"
    database_echo: bool = False

    # Service URLs
    mol_adt_service_url: str = "http://localhost:3002"
    plutus_validator_service_url: str = "http://localhost:3001"

    # IPFS settings
    ipfs_api_url: str = "/ip4/127.0.0.1/tcp/5001"
    ipfs_gateway_url: str = "http://127.0.0.1:8080"

    # Authentication settings
    secret_key: str = "your-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # Password settings
    password_min_length: int = 8
    password_require_uppercase: bool = True
    password_require_lowercase: bool = True
    password_require_numbers: bool = True
    password_require_special_chars: bool = False

    # CORS settings
    allowed_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    allowed_credentials: bool = True
    allowed_methods: list[str] = ["*"]
    allowed_headers: list[str] = ["*"]

    # Rate limiting
    rate_limit_requests_per_minute: int = 100

    # Logging
    log_level: str = "INFO"

    # Simple MCP server - no complex monitoring needed

    @validator("database_url", pre=True)
    def assemble_db_connection(cls, v: Optional[str]) -> str:
        if isinstance(v, str):
            return v
        return f"postgresql://chimia:chimia@localhost:5432/chimiadao_dev"

    @validator("secret_key", pre=True)
    def get_secret_key(cls, v: Optional[str]) -> str:
        if v and v != "your-secret-key-change-in-production":
            return v
        # In development, use a consistent key. In production, this should be random.
        return "dev-secret-key-not-for-production-use-only"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Global settings instance
settings = Settings()