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
    import jwt
    from app.services.auth import signing_key
    assert jwt.decode(signup.json()["token"], signing_key(), algorithms=["HS256"])["kind"] == "user"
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
    db.refresh(user)
    assert user.profile_version == 1
    request_api("PATCH", "/profile", patch, token)
    db.refresh(user)
    assert user.profile_version == 1
    for field, value in [("diet", "jain"), ("allergens", []), ("address", "B"), ("default_budget", 700)]:
        request_api("PATCH", "/profile", {field: value}, token)
    db.refresh(user)
    assert user.profile_version == 5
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


def test_distinct_eval_users_and_isolation(request_api, db):
    import jwt
    from app.services.auth import authenticate, signing_key

    data = {"city": "Pune", "diet": "jain"}
    first, second = [request_api("POST", "/eval/token", data).json()["token"] for _ in range(2)]
    a, b = authenticate(db, first), authenticate(db, second)
    assert a.id != b.id
    assert a.password_hash is None and b.password_hash is None
    claims = jwt.decode(first, signing_key(), algorithms=["HS256"])
    assert claims["kind"] == "eval"
    assert claims["exp"] - claims["iat"] == 14 * 86400
    assert request_api("PATCH", "/profile", {"id": b.id}, first).status_code == 422
    assert request_api("PATCH", "/profile", {"address": "A"}, first).status_code == 200
    assert request_api("GET", "/profile", token=second).json()["address"] is None
    assert request_api("GET", "/profile", token=first).json()["address"] == "A"
    claims["exp"] = claims["iat"] - 1
    expired = jwt.encode(claims, signing_key(), algorithm="HS256")
    assert request_api("GET", "/profile", token=expired).status_code == 401
    assert request_api("GET", "/profile", token=first + "invalid").status_code == 401


def test_rollback_after_signup(db):
    assert db.scalar(select(User).where(User.email == "twiggy@example.org")) is None


def test_reject_invalid_inputs(request_api):
    data = {"city": "Delhi", "diet": "veg"}
    for invalid in [{"budget": -1}, {"diet": "invalid"}, {"allergens": ["unknown"]}]:
        assert request_api("POST", "/eval/token", data | invalid).status_code == 422
    password = secrets.token_urlsafe(18)
    response = request_api("POST", "/auth/signup", {**data, "password": password, "email": "bad"})
    assert response.status_code == 422
    assert password not in response.text


def test_eval_limit(request_api, monkeypatch):
    from app.services.limits import eval_limiter
    from time import monotonic
    from collections import deque
    monkeypatch.setattr(eval_limiter, "history", {})
    data = {"city": "Delhi", "diet": "veg"}
    assert request_api("POST", "/eval/token", dict(data, allergens=["egg"] * 8)).status_code == 422
    eval_limiter.history["127.0.0.1"] = deque([monotonic()] * 60)
    response = request_api("POST", "/eval/token", data)
    assert response.status_code == 429
    assert response.json()["code"] == "RATE_LIMITED"
    assert response.json()["ok"] is False
    eval_limiter.check("203.0.113.1", "127.0.0.1")
    assert "203.0.113.1" in eval_limiter.history


def test_deleted_user(request_api, db):
    from app.services.auth import authenticate
    data = {"city": "Pune", "diet": "veg"}
    token = request_api("POST", "/eval/token", data).json()["token"]
    db.delete(authenticate(db, token))
    db.commit()
    assert request_api("GET", "/profile", token=token).status_code == 401
