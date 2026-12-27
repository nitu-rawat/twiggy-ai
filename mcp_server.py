
import contextvars
import json

import uvicorn
from starlette.types import ASGIApp, Scope, Receive, Send

from mcp.server.fastmcp import FastMCP

from app.database import SessionLocal
from app.models import User
from app.auth import hash_value

from app.commerce import (
    search_restaurants,
    get_menu,
    add_to_cart,
    view_cart,
    preview_order,
    place_order,
    track_order,
    cancel_order,
)


# Authenticated user for the current request
current_user_id = contextvars.ContextVar("current_user_id", default=None)


def get_authenticated_user_id() -> int:
    user_id = current_user_id.get()

    if user_id is None:
        raise PermissionError("Authentication required")

    return user_id


# Bearer authentication middleware
class BearerAuthMiddleware:

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send
    ):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        authorization = headers.get(b"authorization", b"").decode()

        if not authorization.startswith("Bearer "):
            await self.unauthorized(send)
            return

        token = authorization.split(" ", 1)[1].strip()

        if not token:
            await self.unauthorized(send)
            return

        db = SessionLocal()

        try:
            token_hash = hash_value(token)

            user = db.query(User).filter(
                User.token_hash == token_hash
            ).first()

            if not user:
                await self.unauthorized(send)
                return

            user_id = user.id

        finally:
            db.close()

        context_token = current_user_id.set(user_id)

        try:
            await self.app(scope, receive, send)
        finally:
            current_user_id.reset(context_token)

    async def unauthorized(self, send: Send):
        body = json.dumps({
            "error": "Unauthorized",
            "message": "A valid Bearer token is required."
        }).encode()

        await send({
            "type": "http.response.start",
            "status": 401,
            "headers": [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode())
            ]
        })

        await send({
            "type": "http.response.body",
            "body": body
        })


# MCP server
mcp = FastMCP("Twiggy Genie")


@mcp.tool()
def search_restaurants_tool(
    city: str = "",
    cuisine: str = "",
    min_rating: float = 0
):
    """Search restaurants by city, cuisine and rating."""
    return search_restaurants(
        city=city or None,
        cuisine=cuisine or None,
        min_rating=min_rating
    )


@mcp.tool()
def get_menu_tool(restaurant_id: str):
    """Get restaurant menu."""
    return get_menu(restaurant_id)


@mcp.tool()
def add_to_cart_tool(
    dish_id: str,
    quantity: int = 1
):
    """Add a dish to the authenticated user's cart."""
    user_id = get_authenticated_user_id()
    return add_to_cart(user_id, dish_id, quantity)


@mcp.tool()
def view_cart_tool():
    """View the authenticated user's cart."""
    user_id = get_authenticated_user_id()
    return view_cart(user_id)


@mcp.tool()
def preview_order_tool(
    additional_confirmation: bool = False
):
    """Preview the authenticated user's cart."""
    user_id = get_authenticated_user_id()

    return preview_order(
        user_id,
        additional_confirmation=additional_confirmation
    )


@mcp.tool()
def place_order_tool(confirmation_id: str):
    """Place an order after explicit user approval."""
    user_id = get_authenticated_user_id()
    return place_order(user_id, confirmation_id)


@mcp.tool()
def track_order_tool(order_id: int):
    """Track the authenticated user's order."""
    user_id = get_authenticated_user_id()
    return track_order(user_id, order_id)


@mcp.tool()
def cancel_order_tool(order_id: int):
    """Cancel the authenticated user's eligible order."""
    user_id = get_authenticated_user_id()
    return cancel_order(user_id, order_id)


# Create protected Streamable HTTP app
app = mcp.streamable_http_app()
app.add_middleware(BearerAuthMiddleware)


if __name__ == "__main__":
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8001
    )
