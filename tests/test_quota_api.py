from unittest.mock import Mock

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api.ai_routes import router
from backend.ai import quota_budget, quota_guard


app = FastAPI()

app.include_router(router)

client = TestClient(app)


@pytest.fixture
def dependencies(monkeypatch):

    usage = {
        "day": "2026-12-10",
        "operations": {
            "generate_text": {
                "limit": 100,
                "used": 20,
                "remaining": 80
            },
            "embed": {
                "limit": 100,
                "used": 10,
                "remaining": 90
            }
        }
    }

    read_usage = Mock(return_value=usage)

    read_blocks = Mock(return_value={})

    reserve = Mock()

    monkeypatch.setattr(
        quota_budget,
        "get_daily_usage",
        read_usage
    )

    monkeypatch.setattr(
        quota_guard,
        "get_active_blocks",
        read_blocks
    )

    monkeypatch.setattr(
        quota_guard,
        "get_cooldown_minutes",
        lambda: 60
    )

    monkeypatch.setattr(
        quota_budget,
        "reserve_call",
        reserve
    )

    return usage, read_usage, read_blocks, reserve


def test_quota_status(dependencies):

    usage, read_usage, read_blocks, reserve = dependencies

    response = client.get("/api/ai/quota")

    assert response.status_code == 200

    data = response.json()

    assert data["timezone"] == "UTC"

    assert data["operations"] == usage["operations"]

    assert data["cooldown_minutes"] == 60

    assert data["cooldown_active"] is False

    assert data["budget_exceeded"] is False

    assert data["automatic_analysis_available"] is True

    reserve.assert_not_called()


@pytest.mark.parametrize(
    "operation",
    ["generate_text", "embed"]
)
def test_quota_exhausted_budget(
    dependencies, operation
):

    usage, read_usage, read_blocks, reserve = dependencies

    usage["operations"][operation].update({
        "used": 100,
        "remaining": 0
    })

    response = client.get("/api/ai/quota")

    assert response.status_code == 200

    data = response.json()

    assert data["budget_exceeded"] is True

    assert data["budget_blocked_operations"] == [
        operation
    ]

    assert data["automatic_analysis_available"] is False

    reserve.assert_not_called()


def test_quota_active_cooldown(dependencies):

    usage, read_usage, read_blocks, reserve = dependencies

    read_blocks.return_value = {
        "generate_text": "2026-12-10T18:00:00+00:00"
    }

    response = client.get("/api/ai/quota")

    assert response.status_code == 200

    data = response.json()

    assert data["cooldown_active"] is True

    assert data["blocked_operations"] == (
        read_blocks.return_value
    )

    assert data["automatic_analysis_available"] is False


def test_quota_both_budgets_exhausted(dependencies):

    usage, read_usage, read_blocks, reserve = dependencies

    for details in usage["operations"].values():

        details.update({
            "used": 100,
            "remaining": 0
        })

    response = client.get("/api/ai/quota")

    assert response.status_code == 200

    data = response.json()

    assert set(
        data["budget_blocked_operations"]
    ) == {"generate_text", "embed"}

    assert data["automatic_analysis_available"] is False


def test_quota_database_failure(dependencies):

    usage, read_usage, read_blocks, reserve = dependencies

    read_usage.side_effect = RuntimeError(
        "Database unavailable"
    )

    response = client.get("/api/ai/quota")

    assert response.status_code == 503

    assert response.json()["detail"] == (
        "Statistiques des quotas indisponibles."
    )


def test_quota_uses_consistent_timestamp(dependencies):

    usage, read_usage, read_blocks, reserve = dependencies

    response = client.get("/api/ai/quota")

    assert response.status_code == 200

    assert (
        read_usage.call_args.kwargs["now"]
        == read_blocks.call_args.kwargs["now"]
    )
