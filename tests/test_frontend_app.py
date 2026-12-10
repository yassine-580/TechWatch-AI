from pathlib import Path
from unittest.mock import Mock

import requests
import streamlit as st
from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parents[1] / "frontend" / "app.py"


def _response(payload):
    response = Mock()
    response.json.return_value = payload
    response.raise_for_status.return_value = None
    return response


def _stats():
    return {
        "total_articles": 0,
        "total_categories": 0,
        "categories": {},
        "embedding_model": "synthetic-model",
        "articles": [],
    }


def _catalog():
    return {
        "total_articles": 0,
        "analyzed_articles": 0,
        "indexed_articles": 0,
        "pending_articles": 0,
        "articles": [],
    }


def _quota():
    return {
        "day": "2026-12-10",
        "timezone": "UTC",
        "operations": {
            "generate_text": {
                "limit": 100,
                "used": 20,
                "remaining": 80,
            },
            "embed": {
                "limit": 100,
                "used": 10,
                "remaining": 90,
            },
        },
        "cooldown_minutes": 60,
        "cooldown_active": False,
        "blocked_operations": {},
        "budget_exceeded": False,
        "budget_blocked_operations": [],
        "automatic_analysis_available": True,
    }


def _run_app(monkeypatch, get_response):
    monkeypatch.syspath_prepend(str(APP_PATH.parent))
    import frontend_env

    monkeypatch.setattr(frontend_env, "load_dotenv", lambda *_args, **_kwargs: None)
    monkeypatch.setenv(
        "TECHWATCH_API_URL",
        "http://127.0.0.1:8999/api/ai",
    )
    def dispatch_get(url, *args, **kwargs):
        if url.rstrip("/").endswith("/quota"):
            return _response(_quota())

        return get_response(url, *args, **kwargs)

    monkeypatch.setattr(requests, "get", dispatch_get)
    monkeypatch.setattr(requests, "post", Mock())
    st.cache_data.clear()
    return AppTest.from_file(str(APP_PATH), default_timeout=10).run()


def test_dashboard_and_catalog_render_with_synthetic_api_data(monkeypatch):
    responses = [_response(_stats()), _response(_catalog())]
    get_mock = Mock(side_effect=responses)
    at = _run_app(monkeypatch, get_mock)

    assert not at.exception
    assert any("Aucun article indexé." in item.value for item in at.info)
    assert get_mock.call_args.args[0] == "http://127.0.0.1:8999/api/ai/stats"

    at.radio[0].set_value("Catalogue RSS").run()

    assert not at.exception
    assert any("Aucun article collecté." in item.value for item in at.info)

    for page in (
        "Assistant IA",
        "Recherche sémantique",
        "Analyse d'article",
    ):
        at.radio[0].set_value(page).run()
        assert not at.exception


def test_dashboard_shows_timeout_without_crashing(monkeypatch):
    at = _run_app(monkeypatch, Mock(side_effect=requests.Timeout))

    assert not at.exception
    assert any("délai d’attente dépassé" in item.value for item in at.error)


def test_catalog_reports_invalid_json(monkeypatch):
    invalid_response = _response(None)
    invalid_response.json.side_effect = ValueError("invalid JSON")
    at = _run_app(monkeypatch, Mock(return_value=_response(_stats())))
    at.radio[0].set_value("Catalogue RSS").run()
    monkeypatch.setattr(requests, "get", Mock(return_value=invalid_response))
    at.run()

    assert not at.exception
    assert any("catalogue JSON invalide" in item.value for item in at.error)


def test_dashboard_reports_invalid_json(monkeypatch):
    invalid_response = _response(None)
    invalid_response.json.side_effect = ValueError("invalid JSON")
    at = _run_app(monkeypatch, Mock(return_value=invalid_response))

    assert not at.exception
    assert any("statistiques JSON invalides" in item.value for item in at.error)


def test_api_error_reports_status_without_exposing_response_detail(monkeypatch):
    error_response = Mock()
    error_response.status_code = 503
    error_response.json.return_value = {"detail": "synthetic-sensitive-detail"}
    failed_response = _response(None)
    failed_response.raise_for_status.side_effect = requests.HTTPError(
        response=error_response
    )
    post_mock = Mock(return_value=failed_response)
    at = _run_app(monkeypatch, Mock(return_value=_response(_stats())))
    monkeypatch.setattr(requests, "post", post_mock)

    at.radio[0].set_value("Assistant IA").run()
    at.chat_input[0].set_value("Question synthétique").run()

    assert not at.exception
    post_mock.assert_called_once_with(
        "http://127.0.0.1:8999/api/ai/chat",
        json={"question": "Question synthétique", "limit": 3},
        timeout=180,
    )
    assert any("service indisponible (HTTP 503)" in item.value for item in at.error)
    assert all(
        "synthetic-sensitive-detail" not in item.value
        for item in at.error
    )


def test_dashboard_caches_statistics_until_refresh_is_clicked(monkeypatch):
    refreshed_stats = {
        "total_articles": 7,
        "total_categories": 1,
        "categories": {"Cybersécurité": 7},
        "embedding_model": "synthetic-model",
        "articles": [
            {"title": f"Article synthétique {index}", "category": "Cybersécurité"}
            for index in range(7)
        ],
    }
    get_mock = Mock(side_effect=[_response(_stats()), _response(refreshed_stats)])
    at = _run_app(monkeypatch, get_mock)
    assert get_mock.call_count == 1

    at.selectbox[0].select("Toutes").run()
    assert get_mock.call_count == 1

    at.button(key="refresh_dashboard").click().run()
    assert get_mock.call_count == 2
    assert at.metric[0].value == "7"
    assert at.metric[2].value == "7"
    assert not at.exception


def test_dashboard_rejects_incomplete_or_wrongly_typed_statistics(monkeypatch):
    at = _run_app(monkeypatch, Mock(return_value=_response({"total_articles": "bad"})))

    assert not at.exception
    assert any("incomplètes ou invalides" in item.value for item in at.error)


def test_dashboard_reports_inconsistent_statistics(monkeypatch):
    inconsistent = {**_stats(), "total_articles": 1}
    at = _run_app(monkeypatch, Mock(return_value=_response(inconsistent)))

    assert not at.exception
    assert any("statistiques reçues sont incohérentes" in item.value for item in at.error)


def test_dashboard_reports_backend_connection_failure(monkeypatch):
    at = _run_app(monkeypatch, Mock(side_effect=requests.ConnectionError))

    assert not at.exception
    assert any("FastAPI est injoignable" in item.value for item in at.error)


def test_catalog_renders_articles_with_missing_optional_fields(monkeypatch):
    catalog_data = {
        "total_articles": 2,
        "articles": [
            {"title": "Article synthétique", "analyzed": False},
            None,
            {"title": "Analysé", "analyzed": True, "indexed": False},
        ],
    }
    get_mock = Mock(side_effect=[_response(_stats()), _response(catalog_data)])
    at = _run_app(monkeypatch, get_mock)
    at.radio[0].set_value("Catalogue RSS").run()

    assert not at.exception
    assert any("Date non renseignée" in item.value for item in at.caption)
    assert any("Résumé indisponible." in item.value for item in at.text)


def test_assistant_handles_empty_answer_and_no_sources(monkeypatch):
    post_mock = Mock(return_value=_response({"answer": "Réponse synthétique", "sources": []}))
    at = _run_app(monkeypatch, Mock(return_value=_response(_stats())))
    monkeypatch.setattr(requests, "post", post_mock)
    at.radio[0].set_value("Assistant IA").run()
    at.chat_input[0].set_value("Question synthétique").run()

    assert not at.exception
    assert any("Aucune source n’a été fournie" in item.value for item in at.info)
    assert at.session_state.messages[-1]["content"] == "Réponse synthétique"

    post_mock.return_value = _response({})
    at.chat_input[0].set_value("Autre question").run()
    assert not at.exception
    assert any("réponse de l’assistant est incomplète" in item.value for item in at.error)


def test_search_handles_empty_results_and_optional_fields(monkeypatch):
    post_mock = Mock(return_value=_response({"results": []}))
    at = _run_app(monkeypatch, Mock(return_value=_response(_stats())))
    monkeypatch.setattr(requests, "post", post_mock)
    at.radio[0].set_value("Recherche sémantique").run()
    at.text_input[0].set_value("test")
    at.button[0].click().run()
    assert not at.exception
    assert any("Aucun article ne correspond" in item.value for item in at.info)

    post_mock.return_value = _response({"results": [{"title": "Sans URL"}]})
    at.text_input[0].set_value("autre recherche")
    at.button[0].click().run()
    assert not at.exception
    assert any(item.value == "Sans URL" for item in at.subheader)
    assert not at.link_button


def test_analysis_handles_partial_result_without_crashing(monkeypatch):
    post_mock = Mock(return_value=_response({"summary": "Résumé synthétique"}))
    at = _run_app(monkeypatch, Mock(return_value=_response(_stats())))
    monkeypatch.setattr(requests, "post", post_mock)
    at.radio[0].set_value("Analyse d'article").run()
    at.text_input[0].set_value("Titre synthétique")
    at.text_area[0].set_value("Contenu synthétique")
    at.button[0].click().run()

    assert not at.exception
    assert at.metric[0].value == "Non disponible"
    assert any(
        "Résumé synthétique" in item.value
        for item in list(at.markdown) + list(at.text)
    )


def test_post_handles_422_timeout_and_invalid_json(monkeypatch):
    at = _run_app(monkeypatch, Mock(return_value=_response(_stats())))
    at.radio[0].set_value("Assistant IA").run()

    error_response = Mock(status_code=422)
    failed = _response(None)
    failed.raise_for_status.side_effect = requests.HTTPError(response=error_response)
    monkeypatch.setattr(requests, "post", Mock(return_value=failed))
    at.chat_input[0].set_value("Question").run()
    assert any("HTTP 422" in item.value for item in at.error)
    assert not at.exception

    monkeypatch.setattr(requests, "post", Mock(side_effect=requests.Timeout))
    at.chat_input[0].set_value("Question suivante").run()
    assert any("délai d’attente dépassé" in item.value for item in at.error)
    assert not at.exception

    invalid_response = _response(None)
    invalid_response.json.side_effect = ValueError("invalid synthetic JSON")
    monkeypatch.setattr(requests, "post", Mock(return_value=invalid_response))
    at.chat_input[0].set_value("Question finale").run()
    assert any("réponse JSON invalide" in item.value for item in at.error)
    assert not at.exception



def test_dashboard_preserves_gemini_quota_monitoring(monkeypatch):
    at = _run_app(
        monkeypatch,
        Mock(return_value=_response(_stats())),
    )

    assert not at.exception

    metrics = {
        metric.label: metric.value
        for metric in at.metric
    }

    assert metrics["Generation de texte"] == "20/100"
    assert metrics["Embeddings"] == "10/100"
    assert metrics["Blocages actifs"] == "0"

    assert any(
        "Budget disponible pour l'analyse automatique." == item.value
        for item in at.success
    )
