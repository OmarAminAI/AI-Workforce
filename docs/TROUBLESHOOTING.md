# Troubleshooting

## Mission remains pending

Check Redis health, then the API reconciler logs. Keeping the row pending is intentional and
means mission intent was not lost. Restore Redis; do not manually mark the mission failed.

## Mission remains queued

Check `checks.worker` in `/api/v1/health` and inspect worker logs. A stale heartbeat means no
worker has refreshed the TTL. The reconciler will republish stale queued missions.

## Duplicate delivery in logs

At-least-once delivery permits duplicates. One worker obtains the PostgreSQL advisory lock;
others exit without executing. Repeated duplicates usually indicate a worker crash or an
acknowledgement timeout and should be investigated, but are not data corruption.

## Migration refuses to start

Run `alembic current` and `alembic check`. For a pre-Alembic database, follow
`MIGRATION_ADOPTION.md`. Never stamp a drifted schema manually; capture the reported diff
and create an explicit corrective migration or restore a matching backup.

## Build tries to access the internet

The API image requires the tracked `uv.lock` and uses `uv sync --frozen --no-dev`. The web
build uses system fonts and Next.js standalone output. Dependency installation still needs
the package registries unless an organization-provided cache is configured.
