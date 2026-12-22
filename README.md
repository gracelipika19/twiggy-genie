# Twiggy Genie

The Phase 0 FastAPI backend is live on Render.

| Resource | URL |
| --- | --- |
| Backend base URL | https://twiggy-genie-4mck.onrender.com |
| Health check | https://twiggy-genie-4mck.onrender.com/health |
| Swagger UI | https://twiggy-genie-4mck.onrender.com/docs |

`GET /health` returns `{"status":"ok"}` when the service is running.

The eval token endpoint is scheduled for Phase 1, MCP for Phase 4, the web app for Phase 5 and the evaluation runner and results for Phase 6.

## Local setup (PowerShell)

From the repository root with uv installed, run

```powershell
uv venv --python 3.11 .venv
uv pip install --python .venv/Scripts/python.exe -r backend/requirements-dev.txt
Set-Location backend
../.venv/Scripts/python.exe -m pytest -q
../.venv/Scripts/python.exe -m uvicorn app.main:app --port 8000
```

[Check health](http://127.0.0.1:8000/health) for `{"status":"ok"}`. The server reads process variables directly. Use .env.example as a reference. No .env loader is installed. APP_NAME sets the API title and PORT sets the container port.

## Migrations

From backend, set DATABASE_URL to a Neon SQLAlchemy URL using postgresql+psycopg and TLS. Keep credentials outside Git. Run `../.venv/Scripts/python.exe -m alembic upgrade head --sql` for offline SQL or omit --sql to apply migrations. There are no revisions yet.

## Deploy

Import `render.yaml` as a Render Blueprint using the repository root as the Docker build context. The image includes the three JSON datasets under `/service/data`. Phase 0 starts only Uvicorn. Verify `GET /health` after deployment.

To test the image locally, run `docker build -t twiggy-genie .` from the root, then `docker run --rm -p 8000:8000 twiggy-genie`.

### Environment variables

Set these in Render's Environment settings or in your local process environment. Keep real credentials out of Git and the image.

| Variable | Purpose | Phase 0 behavior |
| --- | --- | --- |
| `APP_NAME` | FastAPI title shown in Swagger UI | Defaults to `Twiggy Genie` |
| `PORT` | Uvicorn listening port in Docker | Use Render's assigned value. The image defaults to `8000` locally. |
| `DATABASE_URL` | PostgreSQL connection for Alembic and future application queries | Required for migrations only |
| `JWT_SECRET` | Private signing secret for future authentication | Unused until Phase 1. Leave the example blank and generate a separate random secret per environment before enabling authentication. |

For [Neon PostgreSQL with SQLAlchemy and psycopg 3](https://neon.com/docs/guides/sqlalchemy), use the connection details from Neon with the following driver prefix. Preserve Neon’s TLS options and percent-encode special characters in credentials.

```text
postgresql+psycopg://USER:PASSWORD@HOST/DB?sslmode=require
```

### Phase 1 startup commands (pending)

[Render reserves pre-deploy commands for paid services](https://render.com/docs/deploys#pre-deploy-command). On the free web service, the planned startup sequence is to apply Alembic migrations, seed the dataset idempotently, then start Uvicorn. Each restart must be safe to repeat. Migration and seed startup commands are pending Phase 1. Leave the pre-deploy field empty and keep the current Docker command unchanged.

See [dataset audit](docs/dataset.md) and [architecture](ARCHITECTURE.md).
