from datetime import datetime
from uuid import uuid4

from sqlalchemy import JSON, CheckConstraint, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    type_annotation_map = {datetime: DateTime(timezone=True), list[str]: JSON}


def new_id() -> str:
    return str(uuid4())


class User(Base):
    __tablename__ = "users"
    profile_version: Mapped[int] = mapped_column(server_default="0")
    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    email: Mapped[str | None] = mapped_column(unique=True)
    password_hash: Mapped[str | None]
    address: Mapped[str | None]
    lat: Mapped[float]
    lng: Mapped[float]
    city: Mapped[str]
    diet: Mapped[str]
    allergens: Mapped[list[str]]
    default_budget: Mapped[int | None]
    __table_args__ = (
        CheckConstraint("diet IN ('veg','jain','eggetarian','nonveg')"),
        CheckConstraint("default_budget > 0"),
    )


class SeedState(Base):
    __tablename__ = "seed_state"
    id: Mapped[int] = mapped_column(primary_key=True)
    fingerprint: Mapped[str]


class Restaurant(Base):
    __tablename__ = "restaurants"
    id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    raw_name: Mapped[str]
    city: Mapped[str]
    cuisine: Mapped[str]
    raw_description: Mapped[str]
    description: Mapped[str]
    lat: Mapped[float]
    lng: Mapped[float]
    rating: Mapped[float]
    open_hours: Mapped[str]
    is_open: Mapped[bool]
    price_band: Mapped[int]


class Dish(Base):
    __tablename__ = "dishes"
    id: Mapped[str] = mapped_column(primary_key=True)
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"), index=True)
    raw_name: Mapped[str]
    name: Mapped[str]
    veg_type: Mapped[str]
    jain_friendly: Mapped[bool]
    spice_level: Mapped[int]
    allergens: Mapped[list[str]]
    price: Mapped[int]
    prep_minutes: Mapped[int]
    rating: Mapped[float]
    __table_args__ = (
        CheckConstraint("spice_level BETWEEN 0 AND 5"),
        CheckConstraint("veg_type IN ('veg','egg','nonveg')"),
    )


class Cart(Base):
    __tablename__ = "carts"
    version: Mapped[int] = mapped_column(server_default="0")
    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), unique=True)
    restaurant_id: Mapped[str | None] = mapped_column(ForeignKey("restaurants.id"))


class CartItem(Base):
    __tablename__ = "cart_items"
    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    cart_id: Mapped[str] = mapped_column(ForeignKey("carts.id"))
    dish_id: Mapped[str] = mapped_column(ForeignKey("dishes.id"))
    quantity: Mapped[int]
    __table_args__ = (UniqueConstraint("cart_id", "dish_id"), CheckConstraint("quantity > 0"))


class Order(Base):
    __tablename__ = "orders"
    eta_minutes: Mapped[int | None]
    delivery_fee: Mapped[int] = mapped_column(server_default="0")
    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"))
    address: Mapped[str]
    status: Mapped[str]
    total: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class OrderItem(Base):
    __tablename__ = "order_items"
    dish_name: Mapped[str | None]
    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id"), index=True)
    dish_id: Mapped[str] = mapped_column(ForeignKey("dishes.id"))
    quantity: Mapped[int]
    unit_price: Mapped[int]
    __table_args__ = (CheckConstraint("quantity > 0"),)


class OrderEvent(Base):
    __tablename__ = "order_events"
    __table_args__ = (UniqueConstraint("order_id", "status", name="uq_order_event_status"),)
    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id"), index=True)
    status: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Confirmation(Base):
    __tablename__ = "confirmations"
    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    cart_hash: Mapped[str]
    expires_at: Mapped[datetime]
    used_at: Mapped[datetime | None]
