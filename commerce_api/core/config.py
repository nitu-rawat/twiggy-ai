from functools import lru_cache

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str
    jwt_secret_key: SecretStr = Field(min_length=32)
    jwt_access_token_minutes: int = Field(default=30, gt=0, le=1440)
    allowed_origins: list[str] = ["http://localhost:5173"]

    @field_validator("database_url")
    @classmethod
    def require_supported_database(cls, value: str) -> str:
        if not value.startswith(("postgresql+psycopg://", "sqlite:///")):
            raise ValueError("DATABASE_URL must use PostgreSQL or SQLite")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
