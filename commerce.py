
import secrets
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

from app.database import SessionLocal
from app.models import User, CartItem, Order, OrderConfirmation


# -----------------------------
# DATASET
# -----------------------------

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

restaurants_df = pd.read_csv(DATA_DIR / "restaurants.csv")
dishes_df = pd.read_csv(DATA_DIR / "dishes.csv")


# -----------------------------
# HELPER FUNCTIONS
# -----------------------------

def clean_records(df):
    return (
        df.astype(object)
        .where(pd.notna(df), None)
        .to_dict(orient="records")
    )


def get_dish(dish_id):
    result = dishes_df[
        dishes_df["id"].astype(str) == str(dish_id)
    ]

    if result.empty:
        return None

    return result.iloc[0].to_dict()


def get_restaurant(restaurant_id):
    result = restaurants_df[
        restaurants_df["id"].astype(str) == str(restaurant_id)
    ]

    if result.empty:
        return None

    return result.iloc[0].to_dict()


def is_restaurant_open(restaurant):
    value = restaurant.get("is_open")

    if isinstance(value, str):
        return value.strip().lower() in ("true", "1", "yes")

    return bool(value)


def is_jain_friendly(value):
    if isinstance(value, str):
        return value.strip().lower() in ("true", "1", "yes")

    return bool(value)


# -----------------------------
# SEARCH RESTAURANTS
# -----------------------------

def search_restaurants(
    city=None,
    cuisine=None,
    min_rating=0,
    is_open=True
):
    results = restaurants_df.copy()

    if city:
        results = results[
            results["city"].astype(str).str.contains(
                city, case=False, na=False
            )
        ]

    if cuisine:
        results = results[
            results["cuisine"].astype(str).str.contains(
                cuisine, case=False, na=False
            )
        ]

    if min_rating:
        results = results[
            pd.to_numeric(
                results["rating"], errors="coerce"
            ) >= float(min_rating)
        ]

    if is_open:
        results = results[
            results["is_open"].astype(str).str.lower().isin(
                ["true", "1", "yes"]
            )
        ]

    return clean_records(results)


# -----------------------------
# GET MENU
# -----------------------------

def get_menu(restaurant_id):
    restaurant = get_restaurant(restaurant_id)

    if not restaurant:
        return {"error": "Restaurant not found"}

    menu = dishes_df[
        dishes_df["restaurant_id"].astype(str)
        == str(restaurant_id)
    ]

    return {
        "restaurant": restaurant.get("name"),
        "restaurant_id": restaurant_id,
        "is_open": is_restaurant_open(restaurant),
        "menu": clean_records(menu)
    }


# -----------------------------
# DIET AND ALLERGEN CHECK
# -----------------------------

def check_dish_safety(user, dish):
    diet = str(user.diet or "").strip().lower()

    veg_type = str(
        dish.get("veg_type") or ""
    ).strip().lower()

    if diet == "veg":
        if veg_type not in ("veg", "vegetarian"):
            return (
                "This dish does not match "
                "your vegetarian preference."
            )

    if diet == "jain":
        if not is_jain_friendly(
            dish.get("jain_friendly")
        ):
            return "This dish is not marked as Jain-friendly."

    user_allergens = {
        item.strip().lower()
        for item in str(user.allergens or "").split(";")
        if item.strip()
    }

    dish_allergens = {
        item.strip().lower()
        for item in str(dish.get("allergens") or "").split(";")
        if item.strip()
    }

    matched = user_allergens.intersection(dish_allergens)

    if matched:
        return (
            "Allergen warning: dish contains "
            + ", ".join(sorted(matched))
        )

    return None


# -----------------------------
# ADD TO CART
# -----------------------------

def add_to_cart(user_id, dish_id, quantity=1):
    if quantity < 1:
        return {"error": "Quantity must be at least 1"}

    db = SessionLocal()

    try:
        user = (
            db.query(User)
            .filter(User.id == user_id)
            .first()
        )

        if not user:
            return {"error": "User not found"}

        dish = get_dish(dish_id)

        if not dish:
            return {"error": "Dish not found"}

        restaurant_id = str(dish["restaurant_id"])

        restaurant = get_restaurant(restaurant_id)

        if not restaurant:
            return {"error": "Restaurant not found"}

        if not is_restaurant_open(restaurant):
            return {
                "error": "This restaurant is currently closed"
            }

        safety_error = check_dish_safety(user, dish)

        if safety_error:
            return {"error": safety_error}

        # Prevent mixing dishes from different restaurants.
        existing_cart = (
            db.query(CartItem)
            .filter(CartItem.user_id == user_id)
            .all()
        )

        if existing_cart:
            existing_restaurant = str(
                existing_cart[0].restaurant_id
            )

            if existing_restaurant != restaurant_id:
                return {
                    "error": (
                        "Your cart already contains items "
                        "from another restaurant. "
                        "Please clear your cart first."
                    )
                }

        price = float(dish["price"])

        existing_item = (
            db.query(CartItem)
            .filter(
                CartItem.user_id == user_id,
                CartItem.dish_id == str(dish_id)
            )
            .first()
        )

        if existing_item:
            existing_item.quantity += quantity

        else:
            item = CartItem(
                user_id=user_id,
                dish_id=str(dish_id),
                restaurant_id=restaurant_id,
                dish_name=str(dish["name"]),
                quantity=quantity,
                price=price
            )

            db.add(item)

        db.commit()

        return {
            "message": "Item added to cart successfully",
            "dish": str(dish["name"]),
            "quantity_added": quantity
        }

    except Exception as error:
        db.rollback()
        return {"error": str(error)}

    finally:
        db.close()


# -----------------------------
# VIEW CART
# -----------------------------

def view_cart(user_id):
    db = SessionLocal()

    try:
        items = (
            db.query(CartItem)
            .filter(CartItem.user_id == user_id)
            .all()
        )

        cart_items = []
        total = 0.0

        for item in items:
            subtotal = float(item.price) * item.quantity

            total += subtotal

            cart_items.append({
                "dish_id": item.dish_id,
                "dish_name": item.dish_name,
                "restaurant_id": item.restaurant_id,
                "quantity": item.quantity,
                "price": float(item.price),
                "subtotal": round(subtotal, 2)
            })

        return {
            "user_id": user_id,
            "items": cart_items,
            "total": round(total, 2),
            "item_count": len(cart_items)
        }

    finally:
        db.close()


# -----------------------------
# CREATE ORDER CONFIRMATION
# -----------------------------

def create_order_confirmation(
    user_id,
    additional_confirmed=False
):
    db = SessionLocal()

    try:
        items = (
            db.query(CartItem)
            .filter(CartItem.user_id == user_id)
            .all()
        )

        if not items:
            return {"error": "Your cart is empty"}

        total = sum(
            float(item.price) * item.quantity
            for item in items
        )

        confirmation_id = secrets.token_urlsafe(24)

        expires_at = (
            datetime.utcnow() + timedelta(minutes=5)
        )

        confirmation = OrderConfirmation(
            user_id=user_id,
            confirmation_id=confirmation_id,
            total=round(total, 2),
            expires_at=expires_at,
            is_used=False,
            additional_confirmed=additional_confirmed
        )

        db.add(confirmation)
        db.commit()

        return {
            "confirmation_id": confirmation_id,
            "expires_in_minutes": 5,
            "total": round(total, 2),
            "additional_confirmed": additional_confirmed,
            "message": (
                "Confirmation created. "
                "Explicit user approval is still required."
            )
        }

    except Exception as error:
        db.rollback()
        return {"error": str(error)}

    finally:
        db.close()


# -----------------------------
# PREVIEW ORDER
# -----------------------------

def preview_order(
    user_id,
    additional_confirmation=False
):
    cart = view_cart(user_id)

    if not cart["items"]:
        return {"error": "Your cart is empty"}

    total = cart["total"]

    # Additional confirmation required above ₹2000.
    if total > 2000 and not additional_confirmation:
        return {
            "message": (
                "Your order exceeds ₹2000. "
                "Please ask the user for additional confirmation."
            ),
            "requires_additional_confirmation": True,
            "requires_confirmation": True,
            "cart": cart
        }

    confirmation = create_order_confirmation(
        user_id,
        additional_confirmed=(
            total > 2000 and additional_confirmation
        )
    )

    if "error" in confirmation:
        return confirmation

    return {
        "message": (
            "Review the order and ask the user for "
            "explicit approval before placing it."
        ),
        "requires_confirmation": True,
        "cart": cart,
        "confirmation": confirmation
    }


# -----------------------------
# PLACE ORDER
# -----------------------------

def place_order(user_id, confirmation_id):
    db = SessionLocal()

    try:
        confirmation = (
            db.query(OrderConfirmation)
            .filter(
                OrderConfirmation.user_id == user_id,
                OrderConfirmation.confirmation_id
                == confirmation_id,
                OrderConfirmation.is_used == False
            )
            .first()
        )

        if not confirmation:
            return {
                "error": (
                    "Invalid, already used, or expired "
                    "confirmation ID"
                )
            }

        if datetime.utcnow() > confirmation.expires_at:
            return {"error": "Confirmation ID has expired"}

        items = (
            db.query(CartItem)
            .filter(CartItem.user_id == user_id)
            .all()
        )

        if not items:
            return {"error": "Your cart is empty"}

        total = sum(
            float(item.price) * item.quantity
            for item in items
        )

        if round(total, 2) != round(confirmation.total, 2):
            return {
                "error": (
                    "Cart changed after preview. "
                    "Please preview again."
                )
            }

        # Backend check for high-value orders.
        if (
            total > 2000
            and not confirmation.additional_confirmed
        ):
            return {
                "error": (
                    "Additional confirmation is required "
                    "for orders above ₹2000."
                )
            }

        # Recheck restaurant availability.
        for item in items:
            restaurant = get_restaurant(
                item.restaurant_id
            )

            if (
                not restaurant
                or not is_restaurant_open(restaurant)
            ):
                return {
                    "error": (
                        "A restaurant in your cart "
                        "is currently closed."
                    )
                }

        order = Order(
            user_id=user_id,
            confirmation_id=confirmation_id,
            total=round(total, 2),
            status="PLACED"
        )

        db.add(order)

        confirmation.is_used = True

        for item in items:
            db.delete(item)

        db.commit()
        db.refresh(order)

        return {
            "message": "Order placed successfully",
            "order_id": order.id,
            "total": order.total,
            "status": order.status
        }

    except Exception as error:
        db.rollback()
        return {"error": str(error)}

    finally:
        db.close()


# -----------------------------
# TRACK ORDER
# -----------------------------

def track_order(user_id, order_id):
    db = SessionLocal()

    try:
        order = (
            db.query(Order)
            .filter(
                Order.id == order_id,
                Order.user_id == user_id
            )
            .first()
        )

        if not order:
            return {"error": "Order not found"}

        return {
            "order_id": order.id,
            "status": order.status,
            "total": order.total,
            "created_at": str(order.created_at)
        }

    finally:
        db.close()


# -----------------------------
# CANCEL ORDER
# -----------------------------

def cancel_order(user_id, order_id):
    db = SessionLocal()

    try:
        order = (
            db.query(Order)
            .filter(
                Order.id == order_id,
                Order.user_id == user_id
            )
            .first()
        )

        if not order:
            return {"error": "Order not found"}

        if order.status != "PLACED":
            return {
                "error": "Only PLACED orders can be cancelled.",
                "current_status": order.status
            }

        order.status = "CANCELLED"

        db.commit()

        return {
            "message": "Order cancelled successfully",
            "order_id": order.id,
            "status": order.status
        }

    except Exception as error:
        db.rollback()
        return {"error": str(error)}

    finally:
        db.close()
