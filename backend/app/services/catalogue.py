from math import asin, ceil, cos, radians, sin, sqrt

from sqlalchemy import and_, func, select

from app.models.tables import Dish, Restaurant
from app.services.errors import missing


def eta_minutes(prep_minutes, restaurant_lat, restaurant_lng, user_lat, user_lng):
    a, b = radians(restaurant_lat), radians(user_lat)
    delta = radians(user_lng - restaurant_lng)
    h = sin((b - a) / 2) ** 2 + cos(a) * cos(b) * sin(delta / 2) ** 2
    distance_km = 2 * 6371 * asin(sqrt(min(1, h)))
    return ceil(float(prep_minutes) + distance_km / 25 * 60 + 5)


def search(db, user, *, cuisine=None, veg_only=False, max_price=None, min_rating=None,
           max_eta_minutes=None, city=None, name=None, open_only=True):
    query = (select(Restaurant, func.avg(Dish.prep_minutes))
             .join(Dish).where(Restaurant.city == (city or user.city))
             .group_by(Restaurant.id).order_by(Restaurant.id))
    if open_only:
        query = query.where(Restaurant.is_open.is_(True))
    if cuisine:
        query = query.where(func.lower(Restaurant.cuisine) == cuisine.lower())
    if name:
        query = query.where(Restaurant.name.icontains(name, autoescape=True))
    if min_rating is not None:
        query = query.where(Restaurant.rating >= min_rating)
    eligible = []
    if veg_only:
        eligible.append(Dish.veg_type == "veg")
    if max_price is not None:
        eligible.append(Dish.price <= max_price)
    if eligible:
        # HAVING keeps all dishes in the average while requiring one matching dish.
        query = query.having(func.bool_or(and_(*eligible)))
    results = []
    for row, prep in db.execute(query):
        eta = eta_minutes(prep, row.lat, row.lng, user.lat, user.lng)
        if max_eta_minutes is None or eta <= max_eta_minutes:
            results.append(dict(id=row.id, name=row.name, cuisine=row.cuisine, rating=row.rating,
                                is_open=row.is_open, eta_minutes=eta, description=row.description))
    return results


def menu(db, restaurant_id, *, veg_type=None, max_price=None, max_spice=None, exclude_allergens=()):
    if not db.get(Restaurant, restaurant_id):
        raise missing("Restaurant")
    query = select(Dish).where(Dish.restaurant_id == restaurant_id).order_by(Dish.id)
    if veg_type:
        query = query.where(Dish.veg_type == veg_type)
    if max_price is not None:
        query = query.where(Dish.price <= max_price)
    if max_spice is not None:
        query = query.where(Dish.spice_level <= max_spice)
    return [
        dict(id=d.id, restaurant_id=d.restaurant_id, name=d.name, price=d.price,
             veg_type=d.veg_type, spice_level=d.spice_level, allergens=d.allergens,
             jain_friendly=d.jain_friendly, prep_minutes=d.prep_minutes, rating=d.rating)
        for d in db.scalars(query) if set(exclude_allergens).isdisjoint(d.allergens)
    ]
