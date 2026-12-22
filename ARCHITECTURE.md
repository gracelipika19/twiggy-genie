# Twiggy Genie

## Phase 0

FastAPI mounts a small health router so hosting probes can verify the process is serving HTTP.
Liveness needs no database credentials and makes no claim about database readiness.
Alembic reads DATABASE_URL only during migrations, keeping credentials out of source control.
The container runs Uvicorn as an unprivileged user on the port assigned by the host.

## Planned flow

Next.js chat → backend agent → authenticated Streamable HTTP /mcp → shared services → SQLAlchemy → Neon.
REST routes will use the same services. SSE will carry responses and tool traces back to chat.
