import secrets

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app import database
from app.branches import TEST, check_endpoints, verify_branch
from app.config import Settings


@pytest.fixture(autouse=True)
def block_application_engine(monkeypatch):
    def blocked():
        raise RuntimeError("Use the isolated test session")

    monkeypatch.setattr(database, "engine", blocked)


@pytest.fixture(scope="session")
def connection():
    settings = Settings()
    dev = settings.database_url.get_secret_value()
    if not settings.test_database_url:
        raise RuntimeError("TEST_DATABASE_URL required")
    test = settings.test_database_url.get_secret_value()
    check_endpoints(dev, test)
    engine = create_engine(test, hide_parameters=True)
    with engine.connect() as conn:
        transaction = conn.begin()
        try:
            verify_branch(conn, TEST)
            config = Config("alembic.ini", attributes={"connection": conn})
            command.upgrade(config, "head")
            yield conn
        finally:
            if transaction.is_active:
                transaction.rollback()
    engine.dispose()


@pytest.fixture
def db(connection, monkeypatch):
    monkeypatch.setenv("JWT_SECRET", secrets.token_urlsafe(48))
    with connection.begin_nested() as savepoint:
        with Session(connection, join_transaction_mode="create_savepoint", expire_on_commit=False) as session:
            yield session
        savepoint.rollback()
