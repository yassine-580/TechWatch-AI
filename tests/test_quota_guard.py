from datetime import datetime, timezone, timedelta

import pytest

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from backend.database import database as db
from backend.ai import quota_guard


NOW = datetime(
    2026, 12, 10, 12, 0,
    tzinfo=timezone.utc
)


@pytest.fixture(autouse=True)
def temporary_database(tmp_path, monkeypatch):

    engine = create_engine(
        f"sqlite:///{tmp_path / 'quota.db'}"
    )

    monkeypatch.setattr(db, "engine", engine)

    monkeypatch.setattr(
        db,
        "SessionLocal",
        sessionmaker(bind=engine)
    )

    monkeypatch.setattr(
        quota_guard,
        "load_dotenv",
        lambda: None
    )

    monkeypatch.delenv(
        "GEMINI_QUOTA_COOLDOWN_MINUTES",
        raising=False
    )

    db.initialize_database()

    yield

    engine.dispose()


def test_quota_table_initialized():

    assert inspect(db.engine).has_table(
        "gemini_quota_state"
    )


def test_default_cooldown():

    assert quota_guard.get_cooldown_minutes() == 60


def test_custom_cooldown(monkeypatch):

    monkeypatch.setenv(
        "GEMINI_QUOTA_COOLDOWN_MINUTES", "30"
    )

    assert quota_guard.get_cooldown_minutes() == 30


@pytest.mark.parametrize(
    "value",
    ["0", "-1", "1441", "invalid"]
)
def test_invalid_cooldown(monkeypatch, value):

    monkeypatch.setenv(
        "GEMINI_QUOTA_COOLDOWN_MINUTES", value
    )

    with pytest.raises(ValueError):

        quota_guard.get_cooldown_minutes()


def test_no_active_block():

    assert quota_guard.get_active_blocks(
        now=NOW
    ) == {}


def test_block_operation():

    until = quota_guard.block_operation(
        "generate_text",
        now=NOW
    )

    assert until == (
        "2026-12-10T13:00:00+00:00"
    )

    assert quota_guard.get_active_blocks(
        now=NOW
    ) == {
        "generate_text": until
    }


def test_expired_block():

    quota_guard.block_operation(
        "generate_text",
        now=NOW
    )

    assert quota_guard.get_active_blocks(
        now=NOW + timedelta(minutes=60)
    ) == {}


def test_independent_operations():

    quota_guard.block_operation(
        "generate_text",
        now=NOW
    )

    quota_guard.block_operation(
        "embed",
        now=NOW
    )

    blocks = quota_guard.get_active_blocks(
        now=NOW
    )

    assert set(blocks) == {
        "generate_text",
        "embed"
    }


def test_extend_block():

    quota_guard.block_operation(
        "generate_text",
        now=NOW
    )

    quota_guard.block_operation(
        "generate_text",
        now=NOW + timedelta(minutes=30)
    )

    blocks = quota_guard.get_active_blocks(
        now=NOW
    )

    assert blocks["generate_text"] == (
        "2026-12-10T13:30:00+00:00"
    )


def test_block_persistence():

    quota_guard.block_operation(
        "embed",
        now=NOW
    )

    db.initialize_database()

    assert "embed" in quota_guard.get_active_blocks(
        now=NOW
    )


def test_reject_naive_datetime():

    with pytest.raises(ValueError):

        quota_guard.get_active_blocks(
            now=datetime(2026, 12, 10)
        )


def test_block_cannot_be_shortened(monkeypatch):

    quota_guard.block_operation(
        "embed",
        now=NOW
    )

    monkeypatch.setenv(
        "GEMINI_QUOTA_COOLDOWN_MINUTES", "5"
    )

    quota_guard.block_operation(
        "embed",
        now=NOW
    )

    assert quota_guard.get_active_blocks(
        now=NOW
    )["embed"] == (
        "2026-12-10T13:00:00+00:00"
    )
