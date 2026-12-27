
from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Text
)

from app.database import Base


# -----------------------------
# USER MODEL
# -----------------------------

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String, nullable=False)

    email = Column(String, unique=True, index=True, nullable=True)

    password_hash = Column(String, nullable=True)

    token_hash = Column(String, unique=True, index=True, nullable=True)

    diet = Column(String, default="veg")

    allergens = Column(Text, default="")

    city = Column(String, default="")

    budget = Column(Float, default=500.0)

    address = Column(Text, default="")


# -----------------------------
# CART ITEM MODEL
# -----------------------------

class CartItem(Base):
    __tablename__ = "cart_items"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    dish_id = Column(String, nullable=False)

    restaurant_id = Column(String, nullable=False)

    dish_name = Column(String, nullable=False)

    quantity = Column(Integer, default=1, nullable=False)

    price = Column(Float, nullable=False)


# -----------------------------
# ORDER MODEL
# -----------------------------

class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    confirmation_id = Column(
        String,
        unique=True,
        index=True,
        nullable=False
    )

    total = Column(Float, nullable=False)

    status = Column(String, default="PLACED")

    created_at = Column(DateTime, default=datetime.utcnow)


# -----------------------------
# ORDER CONFIRMATION MODEL
# -----------------------------

class OrderConfirmation(Base):
    __tablename__ = "order_confirmations"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    confirmation_id = Column(
        String,
        unique=True,
        index=True,
        nullable=False
    )

    total = Column(Float, nullable=False)

    expires_at = Column(DateTime, nullable=False)

    is_used = Column(Boolean, default=False)

    # Additional approval for orders above ₹2000
    additional_confirmed = Column(
        Boolean,
        default=False,
        nullable=False
    )
