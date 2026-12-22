from datetime import timedelta

from sqlalchemy import select

from app.config import CommerceSettings
from app.models.tables import Order, OrderEvent, OrderItem
from app.services.errors import ServiceError, missing
from app.services.orders import utc_now

STAGES = ("PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED")


def advance(db, order, now, delays):
    """Call only while holding the order row lock."""
    if order.status in ("CANCELLED", "DELIVERED"):
        return
    current = STAGES.index(order.status)
    for index, seconds in enumerate(delays, start=1):
        due = order.created_at + timedelta(seconds=seconds)
        if due > now:
            break
        if index > current:
            order.status = STAGES[index]
            db.add(OrderEvent(order_id=order.id, status=order.status, created_at=due))


def advance_pending(db, clock=utc_now):
    now = clock()
    delays = CommerceSettings().lifecycle_seconds
    query = (select(Order).where(Order.status.in_(STAGES[:-1]))
             .order_by(Order.id).with_for_update(skip_locked=True)
             .execution_options(populate_existing=True))
    for order in db.scalars(query):
        advance(db, order, now, delays)
    db.commit()


def owned_order(db, user, order_id, clock):
    query = (select(Order).filter_by(id=order_id, user_id=user.id)
             .with_for_update().execution_options(populate_existing=True))
    order = db.scalar(query)
    if order is None:
        raise missing("Order")
    now = clock()
    advance(db, order, now, CommerceSettings().lifecycle_seconds)
    return order, now


def details(db, order):
    items = db.scalars(select(OrderItem).filter_by(order_id=order.id).order_by(OrderItem.dish_id))
    result = dict(id=order.id, restaurant_id=order.restaurant_id, status=order.status,
                  address=order.address, created_at=order.created_at, total=order.total,
                  delivery_fee=order.delivery_fee, eta_minutes=order.eta_minutes,
                  items=[dict(dish_id=i.dish_id, name=i.dish_name, unit_price=i.unit_price,
                              quantity=i.quantity) for i in items])
    db.commit()
    return result


def track_order(db, user, order_id, clock=utc_now):
    order, _ = owned_order(db, user, order_id, clock)
    return details(db, order)


def cancel_order(db, user, order_id, clock=utc_now):
    order, now = owned_order(db, user, order_id, clock)
    if order.status not in ("PLACED", "ACCEPTED"):
        db.commit()  # Preserve any transitions discovered while checking the deadline.
        raise ServiceError("CANNOT_CANCEL", "Only placed or accepted orders can be cancelled.")
    order.status = "CANCELLED"
    db.add(OrderEvent(order_id=order.id, status="CANCELLED", created_at=now))
    return details(db, order)
