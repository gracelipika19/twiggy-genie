from sqlalchemy import inspect

from app.models.tables import Base


def test_migration(db):
    assert len(Base.metadata.tables) == 9
    assert set(Base.metadata.tables) <= set(inspect(db.connection()).get_table_names())
