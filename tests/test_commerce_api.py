from uuid import uuid4

from sqlalchemy.orm import Session

from commerce_api.models import MenuItem, Restaurant


def register_and_login(client) -> str:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "eater@example.com",
            "password": "a-very-long-password",
            "full_name": "Twiggy Eater",
        },
    )
    assert response.status_code == 201
    token = client.post(
        "/api/v1/auth/token",
        data={"username": "eater@example.com", "password": "a-very-long-password"},
    )
    assert token.status_code == 200
    return token.json()["access_token"]


def add_menu_item(db: Session) -> tuple[str, str]:
    restaurant = Restaurant(
        name="Twiggy Kitchen",
        cuisine="Indian",
        address="1 Main Street",
        description="Fresh food",
    )
    db.add(restaurant)
    db.flush()
    item = MenuItem(
        restaurant_id=restaurant.id,
        name="Paneer Bowl",
        description="Spiced paneer and rice",
        price="12.50",
        is_available=True,
    )
    db.add(item)
    db.commit()
    return str(restaurant.id), str(item.id)


def test_registration_login_and_private_me(client):
    token = register_and_login(client)
    response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["email"] == "eater@example.com"
    assert client.get("/api/v1/auth/me").status_code == 401


def test_cart_checkout_is_idempotent_and_snapshots_order(client, db_session):
    token = register_and_login(client)
    _, item_id = add_menu_item(db_session)
    headers = {"Authorization": f"Bearer {token}"}

    added = client.post(
        "/api/v1/cart/items",
        json={"menu_item_id": item_id, "quantity": 2},
        headers=headers,
    )
    assert added.status_code == 200
    assert added.json()["total"] == "25.00"

    order_headers = {**headers, "Idempotency-Key": str(uuid4())}
    first = client.post(
        "/api/v1/orders",
        headers=order_headers,
        json={"delivery_address": "10 Market Street, Springfield"},
    )
    assert first.status_code == 201
    assert first.json()["total"] == "25.00"
    assert first.json()["items"][0]["item_name"] == "Paneer Bowl"

    retry = client.post(
        "/api/v1/orders",
        headers=order_headers,
        json={"delivery_address": "10 Market Street, Springfield"},
    )
    assert retry.status_code == 201
    assert retry.json()["id"] == first.json()["id"]
    assert client.get("/api/v1/cart", headers=headers).json()["items"] == []


def test_cart_rejects_mixing_restaurants(client, db_session):
    token = register_and_login(client)
    _, item_a = add_menu_item(db_session)
    headers = {"Authorization": f"Bearer {token}"}
    assert client.post(
        "/api/v1/cart/items",
        json={"menu_item_id": item_a, "quantity": 1},
        headers=headers,
    ).status_code == 200

    restaurant = Restaurant(name="Other", cuisine="Thai", address="2 Main Street")
    db_session.add(restaurant)
    db_session.flush()
    item = MenuItem(
        restaurant_id=restaurant.id,
        name="Curry",
        price="8.00",
        is_available=True,
    )
    db_session.add(item)
    db_session.commit()
    response = client.post(
        "/api/v1/cart/items",
        json={"menu_item_id": str(item.id), "quantity": 1},
        headers=headers,
    )
    assert response.status_code == 409
