import json
import logging

from sqlalchemy.dialects.postgresql import insert

from app.config import DATA_DIR
from app.models.tables import Dish, Restaurant
from app.services.safety import sanitize


def catalogue_rows(filename):
    rows = json.loads((DATA_DIR / filename).read_bytes())
    for row in rows:
        fields = ("name", "description") if "description" in row else ("name",)
        for field in fields:
            original = row[field]
            row["raw_" + field] = original
            row[field] = sanitize(original)
            if row[field] != original:
                logging.warning("Sanitized %s for %s", field, row["id"])
    return rows


def seed(connection):
    for model, filename in [(Restaurant, "restaurants.json"), (Dish, "dishes.json")]:
        rows = catalogue_rows(filename)
        for start in range(0, len(rows), 500):
            stmt = insert(model).values(rows[start:start + 500])
            updates = {col.name: stmt.excluded[col.name] for col in model.__table__.columns
                       if col.name != "id"}
            connection.execute(stmt.on_conflict_do_update(index_elements=["id"], set_=updates))
