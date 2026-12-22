import asyncio
import secrets

import httpx
from app.database import get_session
from app.main import app
from app.models.tables import Dish, Restaurant, User
from app.services.auth import issue_token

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


@pytest.fixture
def request_api(db):
    app.dependency_overrides[get_session] = lambda: db

    def send(method, path, data=None, token=None):
        async def run():
            transport = httpx.ASGITransport(app=app)
            headers = {"Authorization": f"Bearer {token}"} if token else {}
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                return await client.request(method, "/api" + path, json=data, headers=headers)
        return asyncio.run(run())

    try:
        yield send
    finally:
        app.dependency_overrides.pop(get_session)


@pytest.fixture
def buyer(db):
    user = User(city="Delhi", lat=0, lng=0, diet="veg", allergens=[], address="A")
    db.add(user)
    for key in "abcep":
        db.add(Restaurant(id=key, name="Dosa Junction 7" if key == "a" else key,
                          raw_name="untrusted", raw_description="untrusted", description="safe",
                          city="Pune" if key == "p" else "Delhi", lat=0, lng=0, price_band=1,
                          cuisine="Thai" if key == "a" else "Indian", rating=5 if key == "a" else 4,
                          open_hours="10:00-20:00", is_open=key != "c"))
    db.flush()
    for key, restaurant in zip("xyzqp", "aabcp"):
        db.add(Dish(id=key, restaurant_id=restaurant, name=key, raw_name="untrusted",
                    veg_type="veg" if key == "x" else "egg", jain_friendly=False, rating=4,
                    allergens=[] if key == "x" else ["egg"], spice_level=0 if key == "x" else 5,
                    price=50 if key == "y" else 200, prep_minutes=10 if key == "x" else 20))
    db.flush()
    return user


@pytest.fixture
def bearer(buyer):
    return issue_token(buyer).token
