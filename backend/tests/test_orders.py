import pytest
from sqlalchemy import select

from app.main import app
from app.models.tables import Dish, OrderEvent, OrderItem, Restaurant
from app.services import carts, orders
from app.services.errors import ServiceError


def test_snapshot_and_repeated_call(db, buyer, monkeypatch):
    monkeypatch.setenv("DELIVERY_FEE", "17")
    carts.add_item(db, buyer, "x", 2)
    carts.add_item(db, buyer, "y")
    order = orders.create_order_from_cart(db, buyer)
    db.commit()
    assert order.total == 467 and order.delivery_fee == 17
    assert order.eta_minutes == 25 and order.created_at.utcoffset().total_seconds() == 0
    assert order.status == "PLACED"
    assert db.scalar(select(OrderEvent.status).filter_by(order_id=order.id)) == "PLACED"
    buyer.address = "changed"
    dish = db.get(Dish, "x")
    dish.name, dish.price = "changed", 1
    db.flush()
    item = db.scalar(select(OrderItem).filter_by(order_id=order.id, dish_id="x"))
    assert (item.dish_name, item.unit_price, item.quantity) == ("x", 200, 2)
    assert order.address == "A"
    assert carts.view_cart(db, buyer)["version"] == 3
    with pytest.raises(ServiceError) as failure:
        orders.create_order_from_cart(db, buyer)
    assert failure.value.code == "EMPTY_CART"
    assert "post" not in app.openapi()["paths"].get("/api/orders", {})


def test_closed_at_order_time(db, buyer):
    before = carts.add_item(db, buyer, "x")
    db.get(Restaurant, "a").is_open = False
    db.flush()
    with pytest.raises(ServiceError) as failure:
        orders.create_order_from_cart(db, buyer)
    assert failure.value.code == "RESTAURANT_CLOSED"
    assert carts.view_cart(db, buyer) == before
