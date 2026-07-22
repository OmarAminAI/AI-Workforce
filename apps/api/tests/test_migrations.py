from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from alembic import command
from src.core.adopt_legacy import LegacyAdoptionError, _verify_and_stamp
from src.models import Base


def alembic_config(database_path: Path) -> Config:
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", f"sqlite+aiosqlite:///{database_path.as_posix()}")
    return config


def test_fresh_upgrade_and_downgrade(tmp_path: Path) -> None:
    path = tmp_path / "fresh.sqlite3"
    config = alembic_config(path)
    command.upgrade(config, "head")
    engine = create_engine(f"sqlite:///{path.as_posix()}")
    assert {"alembic_version", "missions", "tasks"} <= set(inspect(engine).get_table_names())
    engine.dispose()

    command.downgrade(config, "base")
    engine = create_engine(f"sqlite:///{path.as_posix()}")
    assert "missions" not in inspect(engine).get_table_names()
    assert "tasks" not in inspect(engine).get_table_names()
    engine.dispose()


def test_verified_legacy_schema_is_stamped_without_data_loss(tmp_path: Path) -> None:
    path = tmp_path / "legacy.sqlite3"
    engine = create_engine(f"sqlite:///{path.as_posix()}")
    Base.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO missions "
                "(id, title, objective, status, priority, config, token_usage) "
                "VALUES (:id, 'legacy', 'legacy objective', 'pending', 'medium', '{}', '{}')"
            ),
            {"id": "00000000000000000000000000000001"},
        )
        _verify_and_stamp(connection)
        assert connection.execute(text("SELECT count(*) FROM missions")).scalar_one() == 1
        revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        assert revision == "20260721_0001"
    engine.dispose()


def test_legacy_adoption_refuses_drift_and_existing_alembic(tmp_path: Path) -> None:
    drift_engine = create_engine(f"sqlite:///{(tmp_path / 'drift.sqlite3').as_posix()}")
    with drift_engine.begin() as connection:
        connection.execute(text("CREATE TABLE missions (id VARCHAR PRIMARY KEY)"))
        with pytest.raises(LegacyAdoptionError, match="differs"):
            _verify_and_stamp(connection)
    drift_engine.dispose()

    managed_engine = create_engine(f"sqlite:///{(tmp_path / 'managed.sqlite3').as_posix()}")
    with managed_engine.begin() as connection:
        connection.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(32))"))
        with pytest.raises(LegacyAdoptionError, match="already managed"):
            _verify_and_stamp(connection)
    managed_engine.dispose()
