from datetime import datetime, timezone, timedelta

import pytest

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from backend.database import database as db
from backend.ai import quota_budget
from backend.ai.exceptions import GeminiBudgetExceeded


NOW = datetime(
    2026, 12, 10, 12, 0,
    tzinfo=timezone.utc
)


@pytest.fixture(autouse=True)
def temporary_database(tmp_path, monkeypatch):

    engine = create_engine(
        f"sqlite:///{tmp_path / 'budget.db'}"
    )

    monkeypatch.setattr(db, "engine", engine)

    monkeypatch.setattr(
        db,
        "SessionLocal",
        sessionmaker(bind=engine)
    )

    monkeypatch.setattr(
        quota_budget,
        "load_dotenv",
        lambda: None
    )

    monkeypatch.delenv(
        "GEMINI_DAILY_GENERATION_BUDGET",
        raising=False
    )

    monkeypatch.delenv(
        "GEMINI_DAILY_EMBEDDING_BUDGET",
        raising=False
    )

    db.initialize_database()

    yield

    engine.dispose()


def test_budget_table_initialized():

    assert inspect(db.engine).has_table(
        "gemini_daily_usage"
    )


def test_default_budgets():

    assert quota_budget.get_daily_budget(
        "generate_text"
    ) == 100

    assert quota_budget.get_daily_budget(
        "embed"
    ) == 100


def test_custom_budget(monkeypatch):

    monkeypatch.setenv(
        "GEMINI_DAILY_GENERATION_BUDGET",
        "20"
    )

    assert quota_budget.get_daily_budget(
        "generate_text"
    ) == 20


@pytest.mark.parametrize(
    "value",
    ["0", "-1", "invalid", "1000001"]
)
def test_invalid_budget(monkeypatch, value):

    monkeypatch.setenv(
        "GEMINI_DAILY_GENERATION_BUDGET",
        value
    )

    with pytest.raises(ValueError):

        quota_budget.get_daily_budget(
            "generate_text"
        )


def test_initial_usage():

    result = quota_budget.get_daily_usage(
        now=NOW
    )

    assert result["operations"]["generate_text"] == {
        "limit": 100,
        "used": 0,
        "remaining": 100
    }


def test_reserve_call():

    quota_budget.reserve_call(
        "generate_text",
        now=NOW
    )

    result = quota_budget.get_daily_usage(
        now=NOW
    )

    assert result["operations"]["generate_text"]["used"] == 1

    assert result["operations"]["generate_text"]["remaining"] == 99


def test_budget_exhausted(monkeypatch):

    monkeypatch.setenv(
        "GEMINI_DAILY_GENERATION_BUDGET",
        "2"
    )

    quota_budget.reserve_call(
        "generate_text",
        now=NOW
    )

    quota_budget.reserve_call(
        "generate_text",
        now=NOW
    )

    with pytest.raises(GeminiBudgetExceeded) as exc:

        quota_budget.reserve_call(
            "generate_text",
            now=NOW
        )

    assert exc.value.operation == "generate_text"

    result = quota_budget.get_daily_usage(
        now=NOW
    )

    assert result["operations"]["generate_text"]["used"] == 2

    assert result["operations"]["generate_text"]["remaining"] == 0


def test_independent_budgets():

    quota_budget.reserve_call(
        "generate_text",
        now=NOW
    )

    quota_budget.reserve_call(
        "embed",
        now=NOW
    )

    quota_budget.reserve_call(
        "embed",
        now=NOW
    )

    result = quota_budget.get_daily_usage(
        now=NOW
    )

    assert result["operations"]["generate_text"]["used"] == 1

    assert result["operations"]["embed"]["used"] == 2


def test_new_day_resets_usage():

    quota_budget.reserve_call(
        "generate_text",
        now=NOW
    )

    tomorrow = NOW + timedelta(days=1)

    result = quota_budget.get_daily_usage(
        now=tomorrow
    )

    assert result["operations"]["generate_text"]["used"] == 0

    assert result["operations"]["generate_text"]["remaining"] == 100

    previous = quota_budget.get_daily_usage(
        now=NOW
    )

    assert previous["operations"]["generate_text"]["used"] == 1


def test_usage_persistence():

    quota_budget.reserve_call(
        "embed",
        now=NOW
    )

    db.initialize_database()

    result = quota_budget.get_daily_usage(
        now=NOW
    )

    assert result["operations"]["embed"]["used"] == 1


def test_invalid_operation():

    with pytest.raises(ValueError):

        quota_budget.reserve_call(
            "unknown",
            now=NOW
        )


def test_reduced_budget(monkeypatch):

    quota_budget.reserve_call(
        "generate_text",
        now=NOW
    )

    quota_budget.reserve_call(
        "generate_text",
        now=NOW
    )

    monkeypatch.setenv(
        "GEMINI_DAILY_GENERATION_BUDGET",
        "1"
    )

    with pytest.raises(GeminiBudgetExceeded):

        quota_budget.reserve_call(
            "generate_text",
            now=NOW
        )

    result = quota_budget.get_daily_usage(
        now=NOW
    )

    assert result["operations"]["generate_text"]["used"] == 2

    assert result["operations"]["generate_text"]["remaining"] == 0


@pytest.mark.parametrize(
    "operation, setting",
    [
        (
            "generate_text",
            "GEMINI_DAILY_GENERATION_BUDGET"
        ),
        (
            "embed",
            "GEMINI_DAILY_EMBEDDING_BUDGET"
        )
    ]
)
def test_concurrent_budget_reservations(
    monkeypatch, operation, setting
):

    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    monkeypatch.setenv(setting, "5")

    barrier = Barrier(20, timeout=15)

    def attempt():

        barrier.wait()

        try:

            quota_budget.reserve_call(
                operation,
                now=NOW
            )

            return True

        except GeminiBudgetExceeded:

            return False

    with ThreadPoolExecutor(
        max_workers=20
    ) as executor:

        futures = [
            executor.submit(attempt)
            for _ in range(20)
        ]

        results = [
            future.result()
            for future in futures
        ]

    assert results.count(True) == 5

    assert results.count(False) == 15

    usage = quota_budget.get_daily_usage(
        now=NOW
    )

    assert usage["operations"][operation] == {
        "limit": 5,
        "used": 5,
        "remaining": 0
    }


def test_concurrent_independent_budgets(
    monkeypatch
):

    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    monkeypatch.setenv(
        "GEMINI_DAILY_GENERATION_BUDGET", "3"
    )

    monkeypatch.setenv(
        "GEMINI_DAILY_EMBEDDING_BUDGET", "4"
    )

    operations = (
        ["generate_text"] * 10
        + ["embed"] * 10
    )

    barrier = Barrier(20, timeout=15)

    def attempt(operation):

        barrier.wait()

        try:

            quota_budget.reserve_call(
                operation,
                now=NOW
            )

            return operation, True

        except GeminiBudgetExceeded:

            return operation, False

    with ThreadPoolExecutor(
        max_workers=20
    ) as executor:

        results = list(
            executor.map(attempt, operations)
        )

    assert results.count(
        ("generate_text", True)
    ) == 3

    assert results.count(
        ("embed", True)
    ) == 4

    assert results.count(
        ("generate_text", False)
    ) == 7

    assert results.count(
        ("embed", False)
    ) == 6

    usage = quota_budget.get_daily_usage(
        now=NOW
    )

    assert usage["operations"]["generate_text"]["used"] == 3

    assert usage["operations"]["embed"]["used"] == 4
