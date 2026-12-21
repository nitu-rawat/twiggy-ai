from uuid import UUID

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from commerce_api.dependencies import DbSession
from commerce_api.models import MenuItem, Restaurant
from commerce_api.schemas import MenuItemRead, RestaurantRead

router = APIRouter(prefix="/restaurants", tags=["restaurants"])


@router.get("", response_model=list[RestaurantRead])
def list_restaurants(db: DbSession, q: str | None = None, cuisine: str | None = None):
    statement = select(Restaurant).where(Restaurant.is_open.is_(True)).order_by(Restaurant.name)
    if q:
        statement = statement.where(Restaurant.name.ilike(f"%{q}%"))
    if cuisine:
        statement = statement.where(Restaurant.cuisine.ilike(cuisine))
    return db.scalars(statement).all()


@router.get("/{restaurant_id}/menu", response_model=list[MenuItemRead])
def get_menu(restaurant_id: UUID, db: DbSession):
    if db.get(Restaurant, restaurant_id) is None:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    return db.scalars(
        select(MenuItem)
        .where(MenuItem.restaurant_id == restaurant_id, MenuItem.is_available.is_(True))
        .order_by(MenuItem.name)
    ).all()
