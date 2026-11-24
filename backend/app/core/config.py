"""Application configuration loaded from environment variables."""

from typing import List, Optional, Union
from pydantic import AnyHttpUrl, field_validator, model_validator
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
    MANIFEST_ENCRYPTION_KEY: Optional[str] = None

    # Database URLs
    DATABASE_URL: str = "postgresql+asyncpg://rewards_user:password@localhost:5432/rewards_db"
    DATABASE_URL_SYNC: str = "postgresql://rewards_user:password@localhost:5432/rewards_db"

    # CORS & Allowed Hosts
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ]
    ALLOWED_HOSTS: List[str] = ["*"]

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        return v

    @field_validator("ALLOWED_HOSTS", mode="before")
    @classmethod
    def assemble_allowed_hosts(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        return v

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        if self.ENVIRONMENT.lower() in ("production", "prod"):
            dev_markers = ("dev_", "must_be_overridden", "password")
            for name, val in [
                ("SECRET_KEY", self.SECRET_KEY),
                ("JWT_SECRET_KEY", self.JWT_SECRET_KEY),
                ("CODE_HMAC_SECRET_KEY", self.CODE_HMAC_SECRET_KEY),
            ]:
                if any(marker in val.lower() for marker in dev_markers):
                    raise ValueError(
                        f"Production environment requires overriding {name} with a high-entropy secret. "
                        f"Default development placeholder detected."
                    )
                if len(val) < 32:
                    raise ValueError(f"{name} must be at least 32 characters in production.")

            if self.JWT_SECRET_KEY == self.CODE_HMAC_SECRET_KEY:
                raise ValueError(
                    "JWT_SECRET_KEY and CODE_HMAC_SECRET_KEY must be distinct for cryptographic domain separation."
                )

            if self.MANIFEST_ENCRYPTION_KEY:
                if len(self.MANIFEST_ENCRYPTION_KEY) < 32:
                    raise ValueError("MANIFEST_ENCRYPTION_KEY must be at least 32 characters in production.")
                if self.MANIFEST_ENCRYPTION_KEY in (self.JWT_SECRET_KEY, self.CODE_HMAC_SECRET_KEY):
                    raise ValueError(
                        "MANIFEST_ENCRYPTION_KEY must be distinct from JWT and HMAC secret keys."
                    )
        return self

    # Analytics Parameter
    POINT_ESTIMATED_VALUE_USD: float = 0.10

    # Admin Bootstrap (optional environment defaults)
    FIRST_SUPERADMIN_EMAIL: Optional[str] = None
    FIRST_SUPERADMIN_PASSWORD: Optional[str] = None
    FIRST_SUPERADMIN_NAME: Optional[str] = None


settings = Settings()
