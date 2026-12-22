import os
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

APP_NAME = os.getenv("APP_NAME", "Twiggy Genie")
DATA_DIR = Path(__file__).resolve().parents[2] / "data"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=DATA_DIR.parent / ".env", extra="ignore", hide_input_in_errors=True
    )
    database_url: SecretStr
    test_database_url: SecretStr | None = None
    jwt_secret: SecretStr


class CommerceSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=DATA_DIR.parent / ".env", extra="ignore")
    delivery_fee: int = Field(default=0, ge=0)


def database_url() -> str:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("Set DATABASE_URL before running migrations")
    return url
