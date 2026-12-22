"""Real row-lock contention, using a fresh schema on the verified test branch."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import timedelta
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateSchema, DropSchema

from app.branches import TEST, verify_branch
from app.models.tables import Base, Cart, CartItem, Dish, Order, OrderEvent, Restaurant, User
from app.services import lifecycle, orders
from app.services.errors import ServiceError


@pytest.fixture
def isolated(connection):
    # Separate backends need committed fixtures. Never expose data to the public schema.
    schema = "race_" + uuid4().hex
    engine = connection.engine.execution_options(schema_translate_map={None: schema})

    @contextmanager
    def session():
        with engine.connect() as conn:
            verify_branch(conn, TEST)
            with Session(conn, expire_on_commit=False) as db:
                yield db
                db.flush()
            conn.commit()

    with engine.begin() as conn:
        verify_branch(conn, TEST)
        conn.execute(CreateSchema(schema))
        Base.metadata.create_all(conn, checkfirst=False)
    try:
        with session() as db:
            db.add(User(id="u", city="Delhi", address="A", lat=0, lng=0, diet="veg", allergens=[]))
            db.add(Restaurant(id="r", name="r", raw_name="r", city="Delhi", cuisine="Thai",
                              description="", raw_description="", lat=0, lng=0, rating=4,
                              open_hours="", is_open=True, price_band=1))
            db.flush()
            db.add(Cart(id="c", user_id="u", restaurant_id="r"))
            db.add(Dish(id="d", restaurant_id="r", name="d", raw_name="d", veg_type="veg",
                        jain_friendly=True, spice_level=0, allergens=[], price=10, prep_minutes=5, rating=4))
            db.flush()
            db.add(CartItem(cart_id="c", dish_id="d", quantity=1))
            db.commit()
        yield session
    finally:
        with engine.begin() as conn:
            verify_branch(conn, TEST)
            conn.execute(DropSchema(schema, cascade=True))


def race(session, action):
    ready = Barrier(2, timeout=20)

    def worker():
        with session() as db:
            user = db.get(User, "u")
            ready.wait()
            try:
                result = action(db, user)
                db.commit()
                return result
            except ServiceError as error:
                db.rollback()
                return error.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(worker) for _ in range(2)]
        return [f.result() for f in futures]


def test_concurrent_orders(isolated):
    def place(db, user):
        return orders.create_order_from_cart(db, user).status

    assert sorted(race(isolated, place)) == ["EMPTY_CART", "PLACED"]
    with isolated() as db:
        assert db.scalar(select(func.count()).select_from(Order)) == 1


def test_concurrent_events(isolated):
    with isolated() as db:
        order = orders.create_order_from_cart(db, db.get(User, "u"))
        db.commit()

    def read(db, user):
        future = order.created_at + timedelta(days=1)
        return lifecycle.track_order(db, user, order.id, lambda: future)["status"]

    assert race(isolated, read) == ["DELIVERED", "DELIVERED"]
    with isolated() as db:
        events = list(db.scalars(select(OrderEvent.status).order_by(OrderEvent.created_at)))
        assert events == list(lifecycle.STAGES)
