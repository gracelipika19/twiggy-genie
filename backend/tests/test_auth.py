import asyncio
import secrets

import httpx
import pytest
from sqlalchemy import select

from app.database import get_session
from app.main import app
from app.models.tables import User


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


def test_signup_login_profile(db, request_api):
    credentials = {"email": "Twiggy@example.org", "password": secrets.token_urlsafe(16)}
    data = dict(credentials, city="Delhi", diet="veg", address="A")
    signup = request_api("POST", "/auth/signup", data)
    assert signup.status_code == 201
    user = db.scalar(select(User).where(User.email == "twiggy@example.org"))
    assert user.password_hash.startswith("$argon2id$")
    assert request_api("POST", "/auth/signup", data).status_code == 409
    login = request_api("POST", "/auth/login", credentials)
    assert login.status_code == 200
    token = login.json()["token"]
    profile = request_api("GET", "/profile", token=token).json()
    assert "password_hash" not in profile
    assert profile["city"] == "Delhi"
    patch = {"city": "Pune", "allergens": ["egg"], "default_budget": 500}
    updated = request_api("PATCH", "/profile", patch, token).json()
    assert updated["lat"] != profile["lat"]
    assert updated["address"] is None
    assert updated["default_budget"] == 500
    assert request_api("GET", "/profile").status_code == 401
    assert request_api("GET", "/profile", token="invalid").status_code == 401
    credentials["password"] = secrets.token_urlsafe(16)
    assert request_api("POST", "/auth/login", credentials).status_code == 401


def test_eval_contract(request_api):
    data = {"city": "Bengaluru", "diet": "eggetarian", "allergens": ["egg"], "budget": 500}
    response = request_api("POST", "/eval/token", data)
    assert response.status_code == 200
    assert list(response.json()) == ["token"]
    profile = request_api("GET", "/profile", token=response.json()["token"]).json()
    assert profile["default_budget"] == 500
    assert profile["allergens"] == ["egg"]
    assert profile["diet"] == "eggetarian"
    assert profile["lat"] == 12.9716
    assert profile["email"] is None
