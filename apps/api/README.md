# AI Workforce OS — Backend API

FastAPI runtime backend for orchestrating autonomous AI workers.

Schema ownership belongs exclusively to Alembic. Run `uv run alembic upgrade head`
before starting either the API or worker. Mission execution runs in the Taskiq worker,
not the FastAPI process.

```bash
uv sync --dev
uv run alembic upgrade head
uv run ruff check src tests alembic
uv run ruff format --check src tests alembic
uv run mypy src
uv run pytest
uv run taskiq worker src.runtime.queue:broker --ack-type when_executed
```
