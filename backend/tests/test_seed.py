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
