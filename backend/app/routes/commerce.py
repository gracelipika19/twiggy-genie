from typing import Literal

from fastapi import APIRouter, Query

from app.routes.auth import CurrentUser, Database
from app.schemas.auth import Allergen, City
from app.services import catalogue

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
