import os
from pathlib import Path

from pydantic import Field, SecretStr, field_validator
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
    lifecycle_seconds: tuple[int, int, int, int] = (20, 40, 60, 90)
    simulator_interval_seconds: int = Field(default=5, ge=1)

    @field_validator("lifecycle_seconds")
    @classmethod
    def increasing(cls, values):
        if values[0] <= 0 or any(a >= b for a, b in zip(values, values[1:])):
            raise ValueError("Use four increasing positive elapsed times")
        return values


def database_url() -> str:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("Set DATABASE_URL before running migrations")
    return url
