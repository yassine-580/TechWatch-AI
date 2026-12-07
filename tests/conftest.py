"""Fixtures partagées pour des tests isolés de la base réelle."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker

from backend.database import database


@pytest.fixture
def isolated_database(monkeypatch: pytest.MonkeyPatch, tmp_path):
    """Redirige les opérations SQLite vers un fichier temporaire."""
    database_path = tmp_path / "test.sqlite"
    database_url = URL.create("sqlite", database=str(database_path))
    test_engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},
    )
    test_session_factory = sessionmaker(bind=test_engine)
    monkeypatch.setattr(database, "engine", test_engine)
    monkeypatch.setattr(database, "SessionLocal", test_session_factory)
    monkeypatch.setattr(database, "DATABASE_PATH", database_path)
    monkeypatch.setattr(database, "DATABASE_URL", database_url)

    yield database

    test_engine.dispose()
