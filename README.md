# Twiggy Genie

Phase 1 adds accounts, profiles, catalogue seeding and evaluation tokens to the FastAPI backend.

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

Pytest uses TEST_DATABASE_URL only for database work. It rejects matching endpoints (including pooled aliases), verifies the test branch ID, migrates inside an outer transaction and rolls back each test savepoint. Ordinary application database connections are blocked during tests. Branch pins live in `backend/app/branches.py`.

## Accounts and eval tokens

- `POST /api/auth/signup` accepts email, password (8–256 characters), city, diet and optional allergens, address, lat/lng and default_budget.
- `POST /api/auth/login` accepts email and password. Both endpoints return a 24-hour bearer token.
- `GET /api/profile` and `PATCH /api/profile` require `Authorization: Bearer <token>`. Only the authenticated profile is accessible. Supply lat and lng together. Changing city resets the old address and coordinates unless replacements are supplied.
- `POST /api/eval/token` creates a fresh passwordless user with a 14-day token. Supply diet, city, allergens and optional budget. Supported diets are veg, jain, eggetarian and nonveg. A city centroid supplies missing coordinates. MCP will reuse this verifier in Phase 4.

This PowerShell example keeps the token in memory. Each invocation creates a new eval user.

```powershell
$base = 'https://twiggy-genie-4mck.onrender.com'
$body = '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
$result = Invoke-RestMethod -Method Post -Uri "$base/api/eval/token" -ContentType 'application/json' -Body $body
Invoke-RestMethod -Uri "$base/api/profile" -Headers @{Authorization="Bearer $($result.token)"} | Select-Object city,diet,default_budget
Remove-Variable result
```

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
