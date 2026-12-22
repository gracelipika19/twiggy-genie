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

## Hosting

Build from the root with `docker build -t twiggy-genie .` and run `docker run --rm -p 8000:8000 twiggy-genie`. Render can import render.yaml as a Blueprint. Verify GET /health after deployment.

See [dataset audit](docs/dataset.md) and [architecture](ARCHITECTURE.md).
