"""Guarded adoption of a pre-Alembic database without changing application data."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import inspect
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from src.core.config import settings
from src.models import Base


class LegacyAdoptionError(RuntimeError):
    """Raised when a database cannot be adopted safely."""


def _verify_and_stamp(connection: Connection) -> None:
    inspector = inspect(connection)
    if "alembic_version" in inspector.get_table_names():
        raise LegacyAdoptionError("Database is already managed by Alembic")

    context = MigrationContext.configure(
        connection,
        opts={"compare_type": connection.dialect.name != "sqlite"},
    )
    differences: list[Any] = compare_metadata(context, Base.metadata)
    if differences:
        rendered = "\n".join(repr(difference) for difference in differences)
        raise LegacyAdoptionError(f"Legacy schema differs from application metadata:\n{rendered}")

    config = Config(str(Path(__file__).parents[2] / "alembic.ini"))
    scripts = ScriptDirectory.from_config(config)
    context.stamp(scripts, "head")


async def adopt_legacy_database() -> None:
    """Verify the live schema exactly, then stamp it at the initial revision."""
    engine = create_async_engine(settings.database_url)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(_verify_and_stamp)
    finally:
        await engine.dispose()


def main() -> None:
    asyncio.run(adopt_legacy_database())


if __name__ == "__main__":
    main()
