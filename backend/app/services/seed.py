import hashlib
import json
import logging

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from app.config import DATA_DIR
from app.models.tables import Dish, Restaurant, SeedState
from app.services.safety import sanitize

# Bump whenever sanitizing or transforming source rows changes.
SEED_VERSION = "1"


def seed(connection):
    sources = [(Restaurant, (DATA_DIR / "restaurants.json").read_bytes()),
               (Dish, (DATA_DIR / "dishes.json").read_bytes())]
    checksum = hashlib.sha256()
    for _, raw in sources:
        checksum.update(hashlib.sha256(raw).digest())
    fingerprint = SEED_VERSION + ":" + checksum.hexdigest()
    previous = connection.scalar(select(SeedState.fingerprint).where(SeedState.id == 1))
    if previous == fingerprint:
        counts = [connection.scalar(select(func.count()).select_from(m)) for m, _ in sources]
        if counts == [120, 3000]:
            return False
    for model, raw in sources:
        upsert(connection, model, catalogue_rows(raw))
    state = insert(SeedState).values(id=1, fingerprint=fingerprint)
    connection.execute(state.on_conflict_do_update(index_elements=["id"], set_={"fingerprint": fingerprint}))
    return True


def catalogue_rows(raw):
    rows = json.loads(raw)
    for row in rows:
        fields = ("name", "description") if "description" in row else ("name",)
        for field in fields:
            original = row[field]
            row["raw_" + field] = original
            row[field] = sanitize(original)
            if row[field] != original:
                logging.warning("Sanitized %s for %s", field, row["id"])
    return rows


def upsert(connection, model, rows):
    for start in range(0, len(rows), 500):
        stmt = insert(model).values(rows[start:start + 500])
        updates = {col.name: stmt.excluded[col.name] for col in model.__table__.columns
                   if col.name != "id"}
        connection.execute(stmt.on_conflict_do_update(index_elements=["id"], set_=updates))
