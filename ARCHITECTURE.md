# Twiggy Genie

## Phase 0

FastAPI mounts a small health router so hosting probes can verify the process is serving HTTP.
Liveness needs no database credentials and makes no claim about database readiness.
Alembic reads DATABASE_URL only during migrations, keeping credentials out of source control.
The container runs Uvicorn as an unprivileged user on the port assigned by the host.

## Phase 1

Startup checks the Neon branch, takes a transaction lock, migrates nine tables and upserts the catalogue by dataset ID.
The seed keeps original names and descriptions for auditing and strips recognized instruction suffixes for display.
Argon2id protects passwords. Normal and passwordless eval users share a JWT verifier that loads the profile by signed subject.
Database tests verify the test branch before writes and roll back each test and the enclosing migration transaction.

## Planned flow

Next.js chat → backend agent → authenticated Streamable HTTP /mcp → shared services → SQLAlchemy → Neon.
REST routes will use the same services. SSE will carry responses and tool traces back to chat.
