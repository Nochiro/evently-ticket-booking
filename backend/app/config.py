from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="EVENTLY_", extra="forbid")

    environment: Literal["development", "test", "production"] = "development"
    database_url: SecretStr
    cors_origins: list[str] = ["http://localhost:5173"]
