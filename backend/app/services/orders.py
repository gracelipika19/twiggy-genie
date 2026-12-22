from datetime import datetime, timezone

from app.models.tables import Order, OrderEvent, OrderItem
from app.services import carts
from app.services.errors import ServiceError


def utc_now():
    return datetime.now(timezone.utc)


def create_order_from_cart(db, user, clock=utc_now):
    """Internal only. The caller owns the transaction and must commit or roll it back."""
    cart = carts.locked_cart(db, user)
    if not cart or not cart.restaurant_id:
        raise ServiceError("EMPTY_CART", "The cart is empty.")
    carts.open_restaurant(db, cart.restaurant_id)
    db.refresh(user)
    snapshot = carts.view_cart(db, user)
    if not snapshot["items"]:
        raise ServiceError("EMPTY_CART", "The cart is empty.")
    if not user.address or not user.address.strip():
        raise ServiceError("ADDRESS_REQUIRED", "Set a delivery address before ordering.", 422)
    # Phase 3: recheck diet, allergens and budget and consume a bound confirmation here.
    now = clock()
    order = Order(user_id=user.id, restaurant_id=cart.restaurant_id, address=user.address,
                  total=snapshot["total"], delivery_fee=snapshot["delivery_fee"],
                  eta_minutes=snapshot["eta_minutes"], status="PLACED", created_at=now)
    db.add(order)
    db.flush()
    for item in snapshot["items"]:
        db.add(OrderItem(order_id=order.id, dish_id=item["dish_id"], dish_name=item["name"],
                         quantity=item["quantity"], unit_price=item["unit_price"]))
    db.add(OrderEvent(order_id=order.id, status="PLACED", created_at=now))
    carts.empty(db, cart)
    db.flush()
    return order
