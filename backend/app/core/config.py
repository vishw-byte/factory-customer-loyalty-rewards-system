"""Application configuration loaded from environment variables."""

from typing import List, Optional, Union
from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    PROJECT_NAME: str = "Factory Loyalty Rewards API"
    API_V1_PREFIX: str = "/api/v1"
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000

    # Cryptography & Secrets
    SECRET_KEY: str = "dev_secret_key_must_be_overridden_in_production_environment_with_hex_64"
    JWT_SECRET_KEY: str = "dev_jwt_secret_key_must_be_overridden_in_production_environment"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    CODE_HMAC_SECRET_KEY: str = "dev_code_hmac_secret_key_must_be_overridden_in_production_environment"

    # Database URLs
    DATABASE_URL: str = "postgresql+asyncpg://rewards_user:password@localhost:5432/rewards_db"
    DATABASE_URL_SYNC: str = "postgresql://rewards_user:password@localhost:5432/rewards_db"

    # CORS
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ]

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        return v

    # Analytics Parameter
    POINT_ESTIMATED_VALUE_USD: float = 0.10

    # Admin Bootstrap (optional environment defaults)
    FIRST_SUPERADMIN_EMAIL: Optional[str] = None
    FIRST_SUPERADMIN_PASSWORD: Optional[str] = None
    FIRST_SUPERADMIN_NAME: Optional[str] = None


settings = Settings()
