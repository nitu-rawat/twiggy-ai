# Twiggy AI

AI-powered food ordering platform using MCP.

## Commerce API

The first component is a FastAPI service backed by PostgreSQL. It provides account
registration and bearer-token authentication, restaurant and menu discovery, a persistent
single-restaurant cart per user, and idempotent order placement with a delivery-address snapshot.
Payment processing is intentionally not simulated; no payment provider has been specified.

### Run locally

1. Install Python 3.12+, PostgreSQL, and [uv](https://docs.astral.sh/uv/).
2. Create a database and copy `.env.example` to `.env`. Set a unique secret with
   `openssl rand -hex 32`.
3. Install dependencies and migrate:

   ```sh
   uv sync --extra dev
   uv run alembic upgrade head
   uv run uvicorn commerce_api.main:app --reload
   ```

The API is available at `http://localhost:8000`; OpenAPI documentation is at `/docs`.

### Test

```sh
uv run pytest
```

### Initial API

- `POST /api/v1/auth/register` and `POST /api/v1/auth/token`
- `GET /api/v1/restaurants` and `GET /api/v1/restaurants/{id}/menu`
- `GET /api/v1/cart`, `POST /api/v1/cart/items`, `PATCH|DELETE /api/v1/cart/items/{item_id}`
- `POST /api/v1/orders` (requires an `Idempotency-Key` header and delivery address)
- `GET /api/v1/orders` and `GET /api/v1/orders/{id}`

Order creation validates restaurant availability and menu-item availability, snapshots item
names and prices, and atomically empties the cart. The cart cannot contain items from multiple
restaurants.
