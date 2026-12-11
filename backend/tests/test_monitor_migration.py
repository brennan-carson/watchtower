from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.monitor import Monitor


@pytest.fixture
def migrated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[tuple[Config, Engine]]:
    backend_dir = Path(__file__).resolve().parents[1]
    database_url = f"sqlite:///{(tmp_path / 'test.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", database_url)
    get_settings.cache_clear()
    config = Config(str(backend_dir / "alembic.ini"))
    config.set_main_option("script_location", str(backend_dir / "migrations"))
    engine = create_engine(database_url)
    try:
        command.upgrade(config, "head")
        yield config, engine
    finally:
        engine.dispose()
        get_settings.cache_clear()


def test_migration_creates_monitors_with_defaults_and_matches_model(
    migrated_db: tuple[Config, Engine],
) -> None:
    config, engine = migrated_db
    assert {"monitors", "checks"}.issubset(inspect(engine).get_table_names())
    with engine.begin() as connection:
        connection.execute(
            text("INSERT INTO monitors (name, url) VALUES (:name, :url)"),
            {"name": "Example", "url": "https://example.com"},
        )
        row = connection.execute(text("SELECT * FROM monitors")).mappings().one()

    assert row["id"] == 1
    assert row["interval_seconds"] == 300
    assert row["timeout_seconds"] == 10
    assert row["expected_status_code"] == 200
    assert row["failure_threshold"] == 2
    assert row["is_active"] == 1
    assert row["created_at"] is not None
    assert row["updated_at"] is not None
    command.check(config)


def test_monitor_model_persists_and_loads(migrated_db: tuple[Config, Engine]) -> None:
    _, engine = migrated_db
    with Session(engine) as session:
        monitor = Monitor(name="Example", url="https://example.com")
        session.add(monitor)
        session.commit()
        monitor_id = monitor.id

    with Session(engine) as session:
        saved = session.get(Monitor, monitor_id)
        assert saved is not None
        assert saved.name == "Example"
        assert saved.url == "https://example.com"
        assert saved.interval_seconds == 300
        assert saved.is_active is True


@pytest.mark.parametrize(
    ("column", "value"),
    [
        ("interval_seconds", 59),
        ("interval_seconds", 86401),
        ("timeout_seconds", 0),
        ("timeout_seconds", 31),
        ("expected_status_code", 99),
        ("expected_status_code", 600),
        ("failure_threshold", 0),
        ("failure_threshold", 11),
    ],
)
def test_migration_rejects_out_of_range_values(
    migrated_db: tuple[Config, Engine], column: str, value: int
) -> None:
    _, engine = migrated_db
    with pytest.raises(IntegrityError), engine.begin() as connection:
        connection.execute(
            text(
                f"INSERT INTO monitors (name, url, {column}) VALUES ('Example', 'http://x', :value)"
            ),
            {"value": value},
        )


def test_migration_can_be_downgraded(migrated_db: tuple[Config, Engine]) -> None:
    config, engine = migrated_db
    command.downgrade(config, "base")
    assert "monitors" not in inspect(engine).get_table_names()
