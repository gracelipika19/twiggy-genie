import os
from pathlib import Path

APP_NAME = os.getenv("APP_NAME", "Twiggy Genie")
DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def database_url() -> str:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("Set DATABASE_URL before running migrations")
    return url
