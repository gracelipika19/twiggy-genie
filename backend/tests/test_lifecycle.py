from datetime import timedelta

import pytest
from sqlalchemy import select

from app.models.tables import OrderEvent
from app.services import carts, lifecycle, orders
from app.services.errors import ServiceError


@pytest.fixture
def order(db, buyer, monkeypatch):
    monkeypatch.setenv("LIFECYCLE_SECONDS", "[20,40,60,90]")
    carts.add_item(db, buyer, "x")
    created = orders.create_order_from_cart(db, buyer)
    db.commit()
    return created


def test_clock_and_catchup(db, buyer, order):
    start = order.created_at
    for seconds, expected in zip([0, 20, 40, 60, 90], lifecycle.STAGES):
        info = lifecycle.track_order(db, buyer, order.id, lambda: start + timedelta(seconds=seconds))
        assert info["status"] == expected
    assert len(list(db.scalars(select(OrderEvent).filter_by(order_id=order.id)))) == 5


def test_missed_ticks(db, buyer, order):
    lifecycle.advance_pending(db, lambda: order.created_at + timedelta(minutes=5))
    assert order.status == "DELIVERED"
    events = db.scalars(select(OrderEvent).filter_by(order_id=order.id).order_by(OrderEvent.created_at))
    assert [(e.created_at - order.created_at).total_seconds() for e in events] == [0, 20, 40, 60, 90]


@pytest.mark.parametrize("seconds", [0, 20, 40])
def test_cancel(db, buyer, order, seconds):
    def clock():
        return order.created_at + timedelta(seconds=seconds)

    if seconds == 40:
        with pytest.raises(ServiceError) as failure:
            lifecycle.cancel_order(db, buyer, order.id, clock)
        assert failure.value.code == "CANNOT_CANCEL"
        assert order.status == "PREPARING"
    else:
        lifecycle.cancel_order(db, buyer, order.id, clock)
        lifecycle.advance_pending(db, lambda: order.created_at + timedelta(days=1))
        assert order.status == "CANCELLED"
        assert lifecycle.track_order(db, buyer, order.id)["status"] == "CANCELLED"


def test_order_access(request_api, order, bearer):
    path = "/orders/" + order.id
    other = request_api("POST", "/eval/token", {"diet": "veg", "city": "Delhi"}).json()["token"]
    for method, url in [("GET", path), ("POST", path + "/cancel")]:
        assert request_api(method, url).status_code == 401
        assert request_api(method, url, token=other).status_code == 404
        assert request_api(method, url, token=bearer).status_code == 200
