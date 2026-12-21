from uuid import UUID

from fastapi import APIRouter

from commerce_api.dependencies import CurrentUser, DbSession
from commerce_api.schemas import CartItemCreate, CartItemUpdate, CartRead
from commerce_api.services import (
    add_cart_item,
    get_or_create_cart,
    remove_cart_item,
    serialize_cart,
    update_cart_item,
)

router = APIRouter(prefix="/cart", tags=["cart"])


@router.get("", response_model=CartRead)
def get_cart(user: CurrentUser, db: DbSession) -> CartRead:
    return serialize_cart(get_or_create_cart(db, user))


@router.post("/items", response_model=CartRead)
def add_item(payload: CartItemCreate, user: CurrentUser, db: DbSession) -> CartRead:
    cart = add_cart_item(db, user, payload.menu_item_id, payload.quantity)
    db.commit()
    return serialize_cart(cart)


@router.patch("/items/{line_id}", response_model=CartRead)
def update_item(
    line_id: UUID, payload: CartItemUpdate, user: CurrentUser, db: DbSession
) -> CartRead:
    cart = update_cart_item(db, user, line_id, payload.quantity)
    db.commit()
    return serialize_cart(cart)


@router.delete("/items/{line_id}", response_model=CartRead)
def delete_item(line_id: UUID, user: CurrentUser, db: DbSession) -> CartRead:
    cart = remove_cart_item(db, user, line_id)
    db.commit()
    return serialize_cart(cart)
