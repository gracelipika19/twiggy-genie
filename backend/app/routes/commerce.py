from typing import Literal

from fastapi import APIRouter, Query

from app.routes.auth import CurrentUser, Database
from app.schemas.auth import Allergen, City
from pydantic import Field
from app.schemas.auth import Input
from app.services import catalogue, carts, lifecycle

router = APIRouter(prefix="/api")


@router.get("/restaurants/search")
def search(db: Database, user: CurrentUser, cuisine: str | None = None, veg_only: bool = False,
           max_price: int | None = Query(None, ge=0), min_rating: float | None = Query(None, ge=0, le=5),
           max_eta_minutes: int | None = Query(None, ge=0), city: City | None = None,
           name: str | None = None, open_only: bool = True):
    return catalogue.search(db, user, cuisine=cuisine, veg_only=veg_only, max_price=max_price,
                            min_rating=min_rating, max_eta_minutes=max_eta_minutes, city=city,
                            name=name, open_only=open_only)


@router.get("/restaurants/{id}/menu")
def menu(id: str, db: Database, user: CurrentUser,
         veg_type: Literal["veg", "egg", "nonveg"] | None = None,
         max_price: int | None = Query(None, ge=0), max_spice: int | None = Query(None, ge=0, le=5),
         exclude_allergens: list[Allergen] = Query(default=[])):
    return catalogue.menu(db, id, veg_type=veg_type, max_price=max_price,
                          max_spice=max_spice, exclude_allergens=exclude_allergens)


class AddItem(Input):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=10000)


class Quantity(Input):
    quantity: int = Field(ge=0, le=10000)


@router.get("/cart")
def view(db: Database, user: CurrentUser):
    return carts.view_cart(db, user)


@router.get("/carts/{cart_id}")
def owned_cart(cart_id: str, db: Database, user: CurrentUser):
    return carts.view_cart(db, user, cart_id)


@router.post("/cart/items")
def add(data: AddItem, db: Database, user: CurrentUser):
    return carts.add_item(db, user, data.dish_id, data.quantity)


@router.patch("/cart/items/{dish_id}")
def change(dish_id: str, data: Quantity, db: Database, user: CurrentUser):
    return carts.set_quantity(db, user, dish_id, data.quantity)


@router.delete("/cart/items/{dish_id}")
def remove(dish_id: str, db: Database, user: CurrentUser):
    return carts.set_quantity(db, user, dish_id, 0)


@router.delete("/cart")
def clear(db: Database, user: CurrentUser):
    return carts.clear_cart(db, user)


@router.get("/orders/{order_id}")
def track(order_id: str, db: Database, user: CurrentUser):
    return lifecycle.track_order(db, user, order_id)


@router.post("/orders/{order_id}/cancel")
def cancel(order_id: str, db: Database, user: CurrentUser):
    return lifecycle.cancel_order(db, user, order_id)
