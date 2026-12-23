from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str

    jwt_secret_key: SecretStr = Field(min_length=32)
    access_token_minutes: int = Field(default=60, gt=0)

    ai_provider: Literal["local", "huggingface"] = "local"
    ai_max_tokens: int = Field(default=2048, gt=0)
    local_model: str = "Qwen/Qwen2.5-1.5B-Instruct"
    hf_token: SecretStr = SecretStr("")
    hf_model: str = "Qwen/Qwen4-35B-A3B"
    hf_base_url: str = "https://router.huggingface.co/v1"
    hf_timeout_seconds: float = Field(default=60, gt=0)

    daily_optimization_limit: int = Field(default=50, gt=0)

    @field_validator("database_url")
    @classmethod
    def use_async_driver(cls, value: str) -> str:
        for scheme in ("postgresql://", "postgres://"):
            if value.startswith(scheme):
                return value.replace(scheme, "postgresql+asyncpg://", 1)
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
