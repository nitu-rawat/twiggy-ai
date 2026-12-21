from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from commerce_api.models import OrderStatus


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    full_name: str = Field(min_length=1, max_length=120)

    @field_validator("full_name", mode="before")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        return value.strip()


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    full_name: str


class TokenRead(BaseModel):
    access_token: str
    token_type: str = "bearer"


class RestaurantRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str
    cuisine: str
    address: str
    is_open: bool


class MenuItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    restaurant_id: UUID
    name: str
    description: str
    price: Decimal
    is_available: bool


class CartItemCreate(BaseModel):
    menu_item_id: UUID
    quantity: int = Field(ge=1, le=50)


class CartItemUpdate(BaseModel):
    quantity: int = Field(ge=1, le=50)


class CartItemRead(BaseModel):
    id: UUID
    menu_item_id: UUID
    name: str
    unit_price: Decimal
    quantity: int
    line_total: Decimal


class CartRead(BaseModel):
    restaurant_id: UUID | None
    items: list[CartItemRead]
    total: Decimal


class OrderCreate(BaseModel):
    delivery_address: str = Field(min_length=5, max_length=300)

    @field_validator("delivery_address", mode="before")
    @classmethod
    def normalize_address(cls, value: str) -> str:
        return value.strip()


class OrderItemRead(BaseModel):
    id: UUID
    menu_item_id: UUID
    item_name: str
    unit_price: Decimal
    quantity: int


class OrderRead(BaseModel):
    id: UUID
    restaurant_id: UUID
    delivery_address: str
    status: OrderStatus
    total: Decimal
    created_at: datetime
    items: list[OrderItemRead]
