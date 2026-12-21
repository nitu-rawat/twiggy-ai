from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from commerce_api.dependencies import CurrentUser, DbSession
from commerce_api.models import Order
from commerce_api.schemas import OrderCreate, OrderRead
from commerce_api.services import place_order, serialize_order

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
def create_order(
    user: CurrentUser,
    db: DbSession,
    payload: OrderCreate,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=128)],
) -> OrderRead:
    order = place_order(db, user, idempotency_key, payload.delivery_address.strip())
    db.commit()
    return serialize_order(order)


@router.get("", response_model=list[OrderRead])
def list_orders(user: CurrentUser, db: DbSession) -> list[OrderRead]:
    orders = db.scalars(
        select(Order)
        .options(selectinload(Order.items))
        .where(Order.user_id == user.id)
        .order_by(Order.created_at.desc())
    ).all()
    return [serialize_order(order) for order in orders]


@router.get("/{order_id}", response_model=OrderRead)
def get_order(order_id: UUID, user: CurrentUser, db: DbSession) -> OrderRead:
    order = db.scalar(
        select(Order)
        .options(selectinload(Order.items))
        .where(Order.id == order_id, Order.user_id == user.id)
    )
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return serialize_order(order)
