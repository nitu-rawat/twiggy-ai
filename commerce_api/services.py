from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from commerce_api.models import (
    Cart,
    CartItem,
    MenuItem,
    Order,
    OrderItem,
    OrderStatus,
    Restaurant,
    User,
)
from commerce_api.schemas import CartItemRead, CartRead, OrderRead


def get_or_create_cart(db: Session, user: User) -> Cart:
    cart = db.scalar(
        select(Cart).options(selectinload(Cart.items).selectinload(CartItem.menu_item)).where(
            Cart.user_id == user.id
        )
    )
    if cart is None:
        cart = Cart(user_id=user.id)
        db.add(cart)
        db.flush()
    return cart


def serialize_cart(cart: Cart) -> CartRead:
    items = [
        CartItemRead(
            id=line.id,
            menu_item_id=line.menu_item_id,
            name=line.menu_item.name,
            unit_price=line.menu_item.price,
            quantity=line.quantity,
            line_total=line.menu_item.price * line.quantity,
        )
        for line in cart.items
    ]
    return CartRead(
        restaurant_id=cart.restaurant_id,
        items=items,
        total=sum((line.line_total for line in items), Decimal("0.00")),
    )


def add_cart_item(db: Session, user: User, menu_item_id: UUID, quantity: int) -> Cart:
    item = db.get(MenuItem, menu_item_id)
    if item is None or not item.is_available:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item unavailable")
    restaurant = db.get(Restaurant, item.restaurant_id)
    if restaurant is None or not restaurant.is_open:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Restaurant is closed")
    cart = get_or_create_cart(db, user)
    if cart.restaurant_id not in (None, item.restaurant_id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cart items must be from a single restaurant; clear the cart first",
        )
    cart.restaurant_id = item.restaurant_id
    line = next((line for line in cart.items if line.menu_item_id == menu_item_id), None)
    if line is None:
        cart.items.append(CartItem(menu_item=item, quantity=quantity))
    else:
        if line.quantity + quantity > 50:
            raise HTTPException(status_code=422, detail="Maximum quantity per item is 50")
        line.quantity += quantity
    db.flush()
    return get_or_create_cart(db, user)


def update_cart_item(db: Session, user: User, line_id: UUID, quantity: int) -> Cart:
    cart = get_or_create_cart(db, user)
    line = next((line for line in cart.items if line.id == line_id), None)
    if line is None:
        raise HTTPException(status_code=404, detail="Cart item not found")
    line.quantity = quantity
    db.flush()
    return get_or_create_cart(db, user)


def remove_cart_item(db: Session, user: User, line_id: UUID) -> Cart:
    cart = get_or_create_cart(db, user)
    line = next((line for line in cart.items if line.id == line_id), None)
    if line is None:
        raise HTTPException(status_code=404, detail="Cart item not found")
    cart.items.remove(line)
    db.flush()
    if not cart.items:
        cart.restaurant_id = None
    return get_or_create_cart(db, user)


def place_order(db: Session, user: User, idempotency_key: str, delivery_address: str) -> Order:
    existing = _find_order_by_idempotency_key(db, user.id, idempotency_key)
    if existing is not None:
        return existing

    cart = db.scalar(
        select(Cart)
        .options(selectinload(Cart.items).selectinload(CartItem.menu_item))
        .where(Cart.user_id == user.id)
        .with_for_update()
    )
    if cart is None or not cart.items or cart.restaurant_id is None:
        raise HTTPException(status_code=409, detail="Cannot place an order with an empty cart")

    existing = _find_order_by_idempotency_key(db, user.id, idempotency_key)
    if existing is not None:
        return existing

    restaurant = db.get(Restaurant, cart.restaurant_id)
    if restaurant is None or not restaurant.is_open:
        raise HTTPException(status_code=409, detail="Restaurant is closed")

    total = Decimal("0.00")
    order_items: list[OrderItem] = []
    for line in cart.items:
        menu_item = db.get(MenuItem, line.menu_item_id)
        if menu_item is None or not menu_item.is_available:
            raise HTTPException(status_code=409, detail=f"{line.menu_item.name} is unavailable")
        total += menu_item.price * line.quantity
        order_items.append(
            OrderItem(
                menu_item_id=menu_item.id,
                item_name=menu_item.name,
                unit_price=menu_item.price,
                quantity=line.quantity,
            )
        )

    order = Order(
        user_id=user.id,
        restaurant_id=restaurant.id,
        delivery_address=delivery_address,
        idempotency_key=idempotency_key,
        status=OrderStatus.PLACED,
        total=total,
        items=order_items,
    )
    db.add(order)
    db.flush()
    cart.items.clear()
    cart.restaurant_id = None
    db.flush()
    return order


def _find_order_by_idempotency_key(db: Session, user_id: UUID, key: str) -> Order | None:
    return db.scalar(
        select(Order)
        .options(selectinload(Order.items))
        .where(Order.user_id == user_id, Order.idempotency_key == key)
    )


def serialize_order(order: Order) -> OrderRead:
    return OrderRead(
        id=order.id,
        restaurant_id=order.restaurant_id,
        delivery_address=order.delivery_address,
        status=order.status,
        total=order.total,
        created_at=order.created_at,
        items=[
            {
                "id": item.id,
                "menu_item_id": item.menu_item_id,
                "item_name": item.item_name,
                "unit_price": item.unit_price,
                "quantity": item.quantity,
            }
            for item in order.items
        ],
    )
