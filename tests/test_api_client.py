from unittest.mock import Mock

import pytest
import requests

from frontend import api_client


@pytest.fixture
def dependencies(monkeypatch):

    response = Mock()

    response.status_code = 200

    response.json.return_value = {
        "answer": "Reponse de test"
    }

    post = Mock(return_value=response)

    interface = Mock()

    monkeypatch.setattr(
        api_client.requests,
        "post",
        post
    )

    monkeypatch.setattr(
        api_client,
        "st",
        interface
    )

    return response, post, interface


def execute():

    return api_client.call_api(
        "http://test/api/ai",
        "chat",
        {"question": "Python"}
    )


def test_success(dependencies):

    response, post, interface = dependencies

    assert execute() == {
        "answer": "Reponse de test"
    }

    interface.error.assert_not_called()

    interface.warning.assert_not_called()

    post.assert_called_once_with(
        "http://test/api/ai/chat",
        json={"question": "Python"},
        timeout=180
    )


@pytest.mark.parametrize(
    "code, message",
    [
        (
            "GEMINI_BUDGET_EXCEEDED",
            "Budget journalier Gemini epuise"
        ),
        (
            "GEMINI_QUOTA_EXCEEDED",
            "Quota Google Gemini atteint"
        ),
        (
            "UNKNOWN",
            "Trop de requetes"
        )
    ]
)
def test_http_429(
    dependencies, code, message
):

    response, post, interface = dependencies

    response.status_code = 429

    response.json.return_value = {
        "detail": {
            "code": code
        }
    }

    assert execute() is None

    interface.warning.assert_called_once()

    assert message in (
        interface.warning.call_args.args[0]
    )

    interface.error.assert_not_called()


def test_http_429_invalid_json(dependencies):

    response, post, interface = dependencies

    response.status_code = 429

    response.json.side_effect = ValueError(
        "Invalid JSON"
    )

    assert execute() is None

    interface.warning.assert_called_once()


def test_http_429_string_detail(dependencies):

    response, post, interface = dependencies

    response.status_code = 429

    response.json.return_value = {
        "detail": "Too many requests"
    }

    assert execute() is None

    assert "Trop de requetes" in (
        interface.warning.call_args.args[0]
    )


def test_http_503(dependencies):

    response, post, interface = dependencies

    response.status_code = 503

    response.raise_for_status.side_effect = (
        requests.HTTPError("Service unavailable")
    )

    assert execute() is None

    interface.error.assert_called_once_with(
        "Service indisponible. Verifiez FastAPI."
    )


def test_connection_failure(dependencies):

    response, post, interface = dependencies

    post.side_effect = requests.ConnectionError(
        "Connection failed"
    )

    assert execute() is None

    interface.error.assert_called_once()


def test_timeout(dependencies):

    response, post, interface = dependencies

    post.side_effect = requests.Timeout(
        "Timeout"
    )

    assert execute() is None

    assert "trop de temps" in (
        interface.error.call_args.args[0]
    )


def test_invalid_success_json(dependencies):

    response, post, interface = dependencies

    response.json.side_effect = ValueError(
        "Invalid JSON"
    )

    assert execute() is None

    interface.error.assert_called_once()
