import os
import sys

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

from app.branches import DEVELOPMENT, PRODUCTION, verify_branch
from app.config import Settings
from app.services.seed import seed


def prepare():
    settings = Settings()
    if len(settings.jwt_secret.get_secret_value().encode()) < 32:
        raise RuntimeError("JWT_SECRET must be at least 32 bytes")
    expected = PRODUCTION if os.getenv("RENDER") == "true" else DEVELOPMENT
    engine = create_engine(settings.database_url.get_secret_value(), hide_parameters=True)
    with engine.begin() as conn:
        verify_branch(conn, expected)
        conn.execute(text("SELECT pg_advisory_xact_lock(704381)"))
        command.upgrade(Config("alembic.ini", attributes={"connection": conn}), "head")
        seed(conn)


if __name__ == "__main__":
    try:
        prepare()
    except Exception as error:
        sys.exit(f"Startup failed ({type(error).__name__}). Check configuration and Neon branch.")
