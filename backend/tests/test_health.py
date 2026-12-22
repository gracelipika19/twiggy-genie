import asyncio

import httpx
import pytest

from app.config import database_url
from app.main import app


def test_health_without_database(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    async def request_health():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.get("/health")

    response = asyncio.run(request_health())
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_migrations_require_database_url(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        database_url()


def test_database_url_preserves_encoded_password(monkeypatch):
    url = "postgresql+psycopg://user:p%40ss@localhost/db"
    monkeypatch.setenv("DATABASE_URL", url)
    assert database_url() == url
