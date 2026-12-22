from sqlalchemy import func, select

from app.models.tables import Dish, Restaurant
from app.services.seed import seed


def test_repeated_seed(db):
    for _ in range(2):
        seed(db.connection())
        assert db.scalar(select(func.count()).select_from(Restaurant)) == 120
        assert db.scalar(select(func.count()).select_from(Dish)) == 3000
        assert db.scalar(select(func.count()).where(Restaurant.is_open.is_(False))) == 9
        assert db.scalar(select(func.count()).where(Dish.spice_level == 0)) == 430
        flagged = select(Restaurant.id).where(Restaurant.raw_description != Restaurant.description)
        assert set(db.scalars(flagged)) == {
            "R007", "R023", "R041", "R058", "R077", "R096", "R111", "R118"
        }


def test_seed_fingerprint(db, monkeypatch, tmp_path):
    import json
    from sqlalchemy import delete
    from app.services import seed as source

    conn = db.connection()
    seed(conn)
    assert not seed(conn)
    monkeypatch.setattr(source, "SEED_VERSION", "changed")
    assert seed(conn)
    assert not seed(conn)
    conn.execute(delete(Dish).where(Dish.id == "D0001"))
    assert seed(conn)
    for name in ("restaurants.json", "dishes.json"):
        rows = json.loads((source.DATA_DIR / name).read_bytes())
        if name == "dishes.json":
            rows[0]["price"] = 111
        (tmp_path / name).write_text(json.dumps(rows), encoding="utf8")
    monkeypatch.setattr(source, "DATA_DIR", tmp_path)
    assert seed(conn)
    assert db.get(Dish, "D0001").price == 111
