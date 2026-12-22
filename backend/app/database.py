from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.config import Settings


@lru_cache
def engine():
    url = Settings().database_url.get_secret_value()
    return create_engine(url, pool_pre_ping=True, hide_parameters=True)


def get_session():
    with Session(engine(), expire_on_commit=False) as session:
        yield session
