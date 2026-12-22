# Twiggy Genie

Phase 2 adds authenticated catalogue search, menus, cart editing, order tracking and cancellation to the FastAPI backend.

| Resource | URL |
| --- | --- |
| Backend base URL | https://twiggy-genie-4mck.onrender.com |
| Health check | https://twiggy-genie-4mck.onrender.com/health |
| Swagger UI | https://twiggy-genie-4mck.onrender.com/docs |

`GET /health` returns `{"status":"ok"}` when the service is running.

MCP is scheduled for Phase 4, the web app for Phase 5 and the evaluation runner and results for Phase 6.

## Local setup (PowerShell)

Create a local `.env` from `.env.example` if needed. Use the development branch for DATABASE_URL and the dedicated test branch for TEST_DATABASE_URL. From the repository root with uv installed, run

```powershell
uv venv --python 3.11 .venv
uv pip install --python .venv/Scripts/python.exe -r backend/requirements-dev.txt
Set-Location backend
../.venv/Scripts/python.exe -m pytest -q
../.venv/Scripts/python.exe -m app.startup
../.venv/Scripts/python.exe -m uvicorn app.main:app --port 8000
```

[Check health](http://127.0.0.1:8000/health) for `{"status":"ok"}`. Pydantic Settings reads the database URLs and signing secret from the repository root `.env`. Process variables take priority.

## Data and tests

Run `python -m app.startup` from backend with the project environment active. This applies Alembic migrations and seeds the development branch. Repeated runs update catalogue records by ID. The seed reads `data/` via `app.config.DATA_DIR`. Never run production preparation from a workstation.

The startup advisory lock covers migration and seed. PostgreSQL stores a checksum of both catalogue files plus `SEED_VERSION`. When it matches and counts are 120 restaurants and 3,000 dishes, startup skips upserts. Bump the version in `app/services/seed.py` after changing sanitization or seed transformations. Matching counts cannot detect manual edits to individual rows.

Pytest uses TEST_DATABASE_URL only for database work. It rejects matching endpoints (including pooled aliases), verifies the test branch ID and blocks the application's normal engine. Most database tests roll back a savepoint inside a migration transaction. Two multi-connection tests commit inside disposable, randomly named schemas on the test branch and remove them afterward. They require schema creation privileges. Branch pins live in `backend/app/branches.py`.

## Accounts and eval tokens

- `POST /api/auth/signup` accepts email, password (8–256 characters), city, diet and optional allergens, address, lat/lng and default_budget.
- `POST /api/auth/login` accepts email and password. Both endpoints return a 24-hour bearer token.
- `GET /api/profile` and `PATCH /api/profile` require `Authorization: Bearer <token>`. Only the authenticated profile is accessible. Supply lat and lng together. Changing city resets the old address and coordinates unless replacements are supplied.
- `POST /api/eval/token` creates a fresh passwordless user with a 14-day token. Supply diet, city, allergens and optional budget. Supported diets are veg, jain, eggetarian and nonveg. A city centroid supplies missing coordinates. MCP will reuse this verifier in Phase 4.

New JWTs contain a signed `kind` of `user` or `eval`. A deleted subject receives 401. The eval endpoint limits requests to 60 per rolling minute per IP per process. It trusts the last X-Forwarded-For entry from Render, falling back to the peer. Direct callers can spoof this header without a trusted proxy. Shared IPs share a quota, restarts reset it and workers do not share counters. A 429 response uses code `RATE_LIMITED`.

This PowerShell example keeps the token in memory. Each invocation creates a new eval user.

```powershell
$base = 'https://twiggy-genie-4mck.onrender.com'
$body = '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
$result = Invoke-RestMethod -Method Post -Uri "$base/api/eval/token" -ContentType 'application/json' -Body $body
Invoke-RestMethod -Uri "$base/api/profile" -Headers @{Authorization="Bearer $($result.token)"} | Select-Object city,diet,default_budget
Remove-Variable result
```

## Commerce API

Send the bearer token with every request below. Errors use `{"ok":false,"code":"...","message":"..."}`. Requests for another user's cart or order return 404.

| Method and path | Inputs and behavior |
| --- | --- |
| GET /api/restaurants/search | Optional cuisine, veg_only, max_price, min_rating, max_eta_minutes, city, name and open_only. Defaults to the profile city and open restaurants. Vegetarian and price filters apply to the same dish. |
| GET /api/restaurants/{id}/menu | Optional veg_type, max_price, max_spice (0–5) and repeated exclude_allergens parameters. |
| GET /api/cart | Current cart, version, subtotal, fee, total and ETA. Empty carts have zero fee and no ETA. |
| GET /api/carts/{cart_id} | Fetch your own cart by ID. |
| POST /api/cart/items | Send `{"dish_id":"D0001","quantity":1}`. Clear the cart before switching restaurants. |
| PATCH /api/cart/items/{dish_id} | Send `{"quantity":2}`. Zero removes the item. |
| DELETE /api/cart/items/{dish_id} | Remove one dish. |
| DELETE /api/cart | Clear all items. |
| GET /api/orders/{order_id} | Return the current status and order snapshot. |
| POST /api/orders/{order_id}/cancel | Allowed while PLACED or ACCEPTED. |

**Order creation is internal only.** The caller of `create_order_from_cart` owns the transaction. Public ordering awaits Phase 3 confirmation, diet, allergen and budget enforcement. Current menu filters are optional and cart contents have no dietary safety guarantee.

## Deploy

Use the existing Render Docker service with repository root as build context and `./Dockerfile`. The image includes the three JSON datasets under `/service/data`. Keep the Docker Command override and pre-deploy command empty. Verify `GET /health` and the eval token example after deployment.

Build locally with `docker build -t twiggy-genie .`. Use development credentials only for local runs.

### Environment variables

Set these in Render's Environment settings or in your local process environment. Keep real credentials out of Git and the image.

| Variable | Purpose | Configuration |
| --- | --- | --- |
| `APP_NAME` | FastAPI title shown in Swagger UI | Defaults to `Twiggy Genie` |
| `PORT` | Uvicorn listening port in Docker | Use Render's assigned value. The image defaults to `8000` locally. |
| `DATABASE_URL` | PostgreSQL connection for migrations, seed and API | Development locally, production on Render |
| `TEST_DATABASE_URL` | Isolated Neon test branch | Local pytest only |
| `JWT_SECRET` | HS256 signing key | Private random value of at least 32 bytes, unique per environment |
| `DELIVERY_FEE` | Whole rupees per nonempty cart | `0` |
| `LIFECYCLE_SECONDS` | Increasing elapsed seconds after placement for ACCEPTED, PREPARING, OUT_FOR_DELIVERY and DELIVERED | `[20,40,60,90]` |
| `SIMULATOR_INTERVAL_SECONDS` | Seconds between background checks | `5` |

For [Neon PostgreSQL with SQLAlchemy and psycopg 3](https://neon.com/docs/guides/sqlalchemy), use the connection details from Neon with the following driver prefix. Preserve Neon’s TLS options and percent-encode special characters in credentials.

```text
postgresql+psycopg://USER:PASSWORD@HOST/DB?sslmode=require
```

### Render startup

[Render reserves pre-deploy commands for paid services](https://render.com/docs/deploys#pre-deploy-command). The Dockerfile runs the command below on every start. [Render sets RENDER=true](https://render.com/docs/environment-variables), which selects the production branch check. Do not set this variable locally. A failed check or migration stops startup.

```sh
python -m app.startup && exec python -m uvicorn app.main:app --host 0.0.0.0 --port "$PORT"
```

See [dataset audit](docs/dataset.md) and [architecture](ARCHITECTURE.md).
