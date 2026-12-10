from unittest.mock import Mock

import pytest
import requests

from streamlit.testing.v1 import AppTest


APP_CODE = """
from frontend.quota_dashboard import show_quota_dashboard

show_quota_dashboard("http://test/api/ai")
"""


@pytest.fixture
def quota_response(monkeypatch):

    data = {
        "day": "2026-12-10",
        "timezone": "UTC",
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
        },
        "cooldown_minutes": 60,
        "cooldown_active": False,
        "blocked_operations": {},
        "budget_exceeded": False,
        "budget_blocked_operations": [],
        "automatic_analysis_available": True
    }

    response = Mock()

    response.json.return_value = data

    get = Mock(return_value=response)

    monkeypatch.setattr(requests, "get", get)

    return data, get


def test_quota_dashboard_success(quota_response):

    data, get = quota_response

    app = AppTest.from_string(APP_CODE).run()

    assert not app.exception

    metrics = {
        metric.label: metric.value
        for metric in app.metric
    }

    assert metrics["Generation de texte"] == "20/100"

    assert metrics["Embeddings"] == "10/100"

    assert metrics["Delai de reprise"] == "60 min"

    assert metrics["Blocages actifs"] == "0"

    assert app.success[0].value == (
        "Budget disponible pour l'analyse automatique."
    )

    get.assert_called_once_with(
        "http://test/api/ai/quota",
        timeout=10
    )


def test_quota_dashboard_exhausted(quota_response):

    data, get = quota_response

    data["operations"]["generate_text"].update({
        "used": 100,
        "remaining": 0
    })

    data["budget_exceeded"] = True

    data["budget_blocked_operations"] = [
        "generate_text"
    ]

    data["automatic_analysis_available"] = False

    app = AppTest.from_string(APP_CODE).run()

    assert not app.exception

    assert len(app.warning) >= 1

    assert len(app.success) == 0


def test_quota_dashboard_cooldown(quota_response):

    data, get = quota_response

    data["cooldown_active"] = True

    data["blocked_operations"] = {
        "embed": "2026-12-10T18:00:00+00:00"
    }

    data["automatic_analysis_available"] = False

    app = AppTest.from_string(APP_CODE).run()

    assert not app.exception

    assert any(
        "blocage" in warning.value.lower()
        for warning in app.warning
    )

    assert len(app.success) == 0


def test_quota_dashboard_api_failure(
    quota_response
):

    data, get = quota_response

    get.side_effect = requests.ConnectionError(
        "API unavailable"
    )

    app = AppTest.from_string(APP_CODE).run()

    assert not app.exception

    assert app.warning[0].value == (
        "Impossible de recuperer les quotas Gemini."
    )


def test_quota_dashboard_reduced_budget(
    quota_response
):

    data, get = quota_response

    data["operations"]["generate_text"].update({
        "limit": 10,
        "used": 20,
        "remaining": 0
    })

    data["budget_exceeded"] = True

    data["budget_blocked_operations"] = [
        "generate_text"
    ]

    data["automatic_analysis_available"] = False

    app = AppTest.from_string(APP_CODE).run()

    assert not app.exception

    assert app.metric[0].value == "20/10"

    assert len(app.warning) >= 1



@pytest.mark.parametrize(
    "payload",
    [{}, {"operations": None}],
)
def test_quota_dashboard_invalid_payload(
    quota_response, payload
):
    data, get = quota_response

    get.return_value.json.return_value = payload

    app = AppTest.from_string(APP_CODE).run()

    assert not app.exception

    assert any(
        "invalides ou incompletes" in warning.value
        for warning in app.warning
    )

    assert len(app.success) == 0
