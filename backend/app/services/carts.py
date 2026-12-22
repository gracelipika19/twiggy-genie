from sqlalchemy import delete, select

from app.config import CommerceSettings
from app.models.tables import Cart, CartItem, Dish, Restaurant, User
from app.services.catalogue import eta_minutes
from app.services.errors import ServiceError, missing


def locked_cart(db, user):
    # Serialize first-cart creation and every mutation for this user.
    db.scalar(select(User.id).where(User.id == user.id).with_for_update())
    return db.scalar(select(Cart).where(Cart.user_id == user.id)
                     .with_for_update().execution_options(populate_existing=True))


def open_restaurant(db, restaurant_id):
    restaurant = db.get(Restaurant, restaurant_id, populate_existing=True, with_for_update={"read": True})
    if not restaurant or not restaurant.is_open:
        raise ServiceError("RESTAURANT_CLOSED", "This restaurant is closed.")
    return restaurant


def view_cart(db, user, cart_id=None):
    cart = db.scalar(select(Cart).where(Cart.user_id == user.id).execution_options(populate_existing=True))
    if cart_id and (not cart or cart.id != cart_id):
        raise missing("Cart")
    items = []
    if cart:
        query = (select(Dish, CartItem.quantity).join(CartItem)
                 .where(CartItem.cart_id == cart.id).order_by(Dish.id))
        for dish, qty in db.execute(query):
            items.append(dict(dish_id=dish.id, name=dish.name, unit_price=dish.price,
                              quantity=qty, prep_minutes=dish.prep_minutes))
    subtotal = sum(item["unit_price"] * item["quantity"] for item in items)
    fee = CommerceSettings().delivery_fee if items else 0
    eta = None
    if items:
        restaurant = db.get(Restaurant, cart.restaurant_id)
        prep = max(item["prep_minutes"] for item in items)
        eta = eta_minutes(prep, restaurant.lat, restaurant.lng, user.lat, user.lng)
    return dict(id=cart.id if cart else None, version=cart.version if cart else 0,
                restaurant_id=cart.restaurant_id if cart else None, items=items,
                subtotal=subtotal, delivery_fee=fee, total=subtotal + fee, eta_minutes=eta)


def finish(db, user, cart):
    cart.version += 1
    db.flush()
    result = view_cart(db, user)
    db.commit()
    return result


def add_item(db, user, dish_id, quantity=1):
    if quantity < 1:
        raise ServiceError("INVALID_QUANTITY", "Use a positive quantity.", 422)
    cart = locked_cart(db, user)
    dish = db.get(Dish, dish_id)
    if not dish:
        raise missing("Dish")
    open_restaurant(db, dish.restaurant_id)
    if cart and cart.restaurant_id and cart.restaurant_id != dish.restaurant_id:
        raise ServiceError("DIFFERENT_RESTAURANT", "Clear the cart before switching restaurants.")
    # Phase 3: check diet, allergens and budget before changing the cart.
    if cart is None:
        cart = Cart(user_id=user.id)
        db.add(cart)
        db.flush()
    cart.restaurant_id = dish.restaurant_id
    item = db.scalar(select(CartItem).filter_by(cart_id=cart.id, dish_id=dish_id))
    if item:
        item.quantity += quantity
    else:
        db.add(CartItem(cart_id=cart.id, dish_id=dish_id, quantity=quantity))
    return finish(db, user, cart)


def set_quantity(db, user, dish_id, quantity):
    if quantity < 0:
        raise ServiceError("INVALID_QUANTITY", "Quantity cannot be negative.", 422)
    cart = locked_cart(db, user)
    item = cart and db.scalar(select(CartItem).filter_by(cart_id=cart.id, dish_id=dish_id))
    if not item:
        raise missing("Cart item")
    if quantity:
        open_restaurant(db, cart.restaurant_id)
        item.quantity = quantity
    else:
        db.delete(item)
        db.flush()
        if not db.scalar(select(CartItem.id).filter_by(cart_id=cart.id).limit(1)):
            cart.restaurant_id = None
    return finish(db, user, cart)


def empty(db, cart):
    db.execute(delete(CartItem).where(CartItem.cart_id == cart.id))
    cart.restaurant_id = None
    cart.version += 1


def clear_cart(db, user):
    cart = locked_cart(db, user)
    if cart:
        empty(db, cart)
        db.flush()
    result = view_cart(db, user)
    db.commit()
    return result
