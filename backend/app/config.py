import os

APP_NAME = os.getenv("APP_NAME", "Twiggy Genie")


def database_url() -> str:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("Set DATABASE_URL before running migrations")
    return url
