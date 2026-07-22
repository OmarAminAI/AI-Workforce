# Operations

## Start the core platform

```bash
cp .env.example .env
docker compose up --build
```

Compose starts PostgreSQL and Redis, runs the one-shot `migrate` service, then starts the
API and worker only after migration succeeds. Redis AOF is enabled. The web image runs the
Next.js standalone server.

## Health

`GET /api/v1/health` reports `database`, `redis`, and `worker`. A missing worker heartbeat
makes the response body `degraded`; the health endpoint itself remains HTTP 200 so callers
can inspect individual checks. Liveness checks only the API process; readiness checks the
database.

## Graceful shutdown

The worker uses `when_executed` acknowledgement, a 30-second broker shutdown window, and a
30-second task drain window. If the process is killed after those windows, Redis can
redeliver the unacknowledged mission. Runtime idempotency and the advisory lock make that
safe.

## Quality gates

```bash
cd apps/api
uv run ruff check src tests alembic
uv run ruff format --check src tests alembic
uv run mypy src
uv run pytest

cd ../web
npm run lint
npm run typecheck
npm test
npm run build
```
