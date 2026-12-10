from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from backend.integration import pipeline
from backend.ai.exceptions import GeminiQuotaExceeded


def make_article(article_id):

    return SimpleNamespace(
        id=article_id,
        title=f"Article {article_id}",
        content="Contenu technologique de test.",
        link=f"https://example.com/{article_id}"
    )


def make_analysis():

    return {
        "summary": "Resume de test",
        "category": "Intelligence artificielle",
        "keywords": ["IA", "Python"],
        "score": 80,
        "score_details": {"total": 80},
        "indexed": False
    }


@pytest.fixture
def dependencies(monkeypatch):

    saved = {}

    def save(article_id, analysis):

        saved[article_id] = dict(
            analysis,
            indexed=False
        )

    def mark(article_id):

        saved[article_id]["indexed"] = True

    monkeypatch.setattr(
        pipeline,
        "initialize_database",
        Mock()
    )

    monkeypatch.setattr(
        pipeline,
        "get_articles",
        lambda: [
            make_article(1),
            make_article(2),
            make_article(3)
        ]
    )

    monkeypatch.setattr(
        pipeline,
        "get_analysis",
        lambda article_id: saved.get(article_id)
    )

    monkeypatch.setattr(
        pipeline,
        "save_analysis",
        Mock(side_effect=save)
    )

    monkeypatch.setattr(
        pipeline,
        "mark_indexed",
        Mock(side_effect=mark)
    )

    analyzer = Mock()
    analyzer.analyze.return_value = make_analysis()

    store = Mock()

    store.collection.get.return_value = {
        "ids": []
    }

    return analyzer, store, saved


def test_stop_on_generation_quota(dependencies):

    analyzer, store, saved = dependencies

    analyzer.analyze.side_effect = (
        GeminiQuotaExceeded("generate_text")
    )

    result = pipeline.ArticlePipeline(
        analyzer, store
    ).run()

    assert result["processed"] == 1
    assert result["failed"] == 1
    assert result["quota_exceeded"] is True
    assert result["quota_operation"] == "generate_text"

    assert analyzer.analyze.call_count == 1

    store.add_article.assert_not_called()

    assert saved == {}


def test_stop_on_embedding_quota(dependencies):

    analyzer, store, saved = dependencies

    store.add_article.side_effect = (
        GeminiQuotaExceeded("embed")
    )

    result = pipeline.ArticlePipeline(
        analyzer, store
    ).run()

    assert result["processed"] == 1
    assert result["analyzed"] == 1
    assert result["indexed"] == 0
    assert result["failed"] == 1
    assert result["quota_exceeded"] is True
    assert result["quota_operation"] == "embed"

    assert analyzer.analyze.call_count == 1

    assert store.add_article.call_count == 1

    assert saved[1]["indexed"] is False

    pipeline.mark_indexed.assert_not_called()


def test_keep_previous_success(dependencies):

    analyzer, store, saved = dependencies

    analyzer.analyze.side_effect = [
        make_analysis(),
        GeminiQuotaExceeded("generate_text")
    ]

    result = pipeline.ArticlePipeline(
        analyzer, store
    ).run()

    assert result["processed"] == 2
    assert result["analyzed"] == 1
    assert result["indexed"] == 1
    assert result["failed"] == 1
    assert result["quota_exceeded"] is True

    assert saved[1]["indexed"] is True

    assert 2 not in saved
    assert 3 not in saved


def test_resume_after_embedding_quota(dependencies):

    analyzer, store, saved = dependencies

    store.add_article.side_effect = (
        GeminiQuotaExceeded("embed")
    )

    service = pipeline.ArticlePipeline(
        analyzer, store
    )

    first = service.run(limit=1)

    assert first["quota_exceeded"] is True
    assert first["analyzed"] == 1

    store.add_article.side_effect = None

    analyzer.analyze.reset_mock()

    second = service.run(limit=1)

    assert second["quota_exceeded"] is False
    assert second["quota_operation"] is None
    assert second["analyzed"] == 0
    assert second["indexed"] == 1

    analyzer.analyze.assert_not_called()

    assert saved[1]["indexed"] is True


def test_normal_error_does_not_stop_cycle(dependencies):

    analyzer, store, saved = dependencies

    analyzer.analyze.side_effect = [
        RuntimeError("Erreur ordinaire"),
        make_analysis(),
        make_analysis()
    ]

    result = pipeline.ArticlePipeline(
        analyzer, store
    ).run()

    assert result["processed"] == 3
    assert result["failed"] == 1
    assert result["indexed"] == 2
    assert result["quota_exceeded"] is False

    assert analyzer.analyze.call_count == 3


def test_success_without_quota_error(dependencies):

    analyzer, store, saved = dependencies

    result = pipeline.ArticlePipeline(
        analyzer, store
    ).run()

    assert result["processed"] == 3
    assert result["analyzed"] == 3
    assert result["indexed"] == 3
    assert result["failed"] == 0
    assert result["quota_exceeded"] is False
    assert result["quota_operation"] is None


@pytest.mark.parametrize(
    "operation",
    ["generate_text", "embed"]
)
def test_stop_on_daily_budget(dependencies, operation):

    from backend.ai.exceptions import GeminiBudgetExceeded

    analyzer, store, saved = dependencies

    if operation == "generate_text":

        analyzer.analyze.side_effect = (
            GeminiBudgetExceeded(operation)
        )

    else:

        store.add_article.side_effect = (
            GeminiBudgetExceeded(operation)
        )

    result = pipeline.ArticlePipeline(
        analyzer, store
    ).run()

    assert result["processed"] == 1
    assert result["failed"] == 1
    assert result["budget_exceeded"] is True
    assert result["budget_operation"] == operation
    assert result["quota_exceeded"] is False

    assert analyzer.analyze.call_count == 1


def test_budget_available(dependencies):

    analyzer, store, saved = dependencies

    result = pipeline.ArticlePipeline(
        analyzer, store
    ).run()

    assert result["budget_exceeded"] is False
    assert result["budget_operation"] is None
    assert result["indexed"] == 3
