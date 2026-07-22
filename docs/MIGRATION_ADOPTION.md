# Legacy database adoption

New databases must use `alembic upgrade head`. Do not run SQLAlchemy `create_all()` in an
application process.

For a database created by the former startup behavior:

1. Back up the database.
2. Stop API and worker processes.
3. Point `DATABASE_URL` at the legacy database.
4. Run `uv run python -m src.core.adopt_legacy` from `apps/api`.
5. Run `uv run alembic current` and confirm `20260721_0001 (head)`.
6. Start the normal Compose topology.

The adoption command refuses any database that already has `alembic_version`. It compares
the live schema with SQLAlchemy metadata and aborts on missing tables, columns, indexes,
constraints, nullability, or PostgreSQL type drift. Only an exact legacy schema is stamped;
no application table or row is created, dropped, or rewritten.
