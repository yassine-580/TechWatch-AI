from types import SimpleNamespace
from unittest.mock import Mock, patch

from backend.integration.pipeline import ArticlePipeline


def make_article():

    return SimpleNamespace(
        id=1,
        title="Python et IA",
        content="Article technologique de test.",
        link="https://example.com/python"
    )


@patch("backend.integration.pipeline.mark_indexed")
@patch("backend.integration.pipeline.save_analysis")
@patch("backend.integration.pipeline.get_analysis")
@patch("backend.integration.pipeline.get_articles")
@patch("backend.integration.pipeline.initialize_database")
def test_pipeline_success(
    init, articles, get_analysis,
    save_analysis, mark_indexed
):

    articles.return_value = [make_article()]
    get_analysis.return_value = None

    analyzer = Mock()
    store = Mock()

    analyzer.analyze.return_value = {
        "summary": "Resume de test",
        "category": "Intelligence artificielle",
        "keywords": ["Python", "IA", "Code"],
        "score": 80,
        "score_details": {"total": 80}
    }

    pipeline = ArticlePipeline(analyzer, store)

    result = pipeline.run()

    assert result["analyzed"] == 1
    assert result["indexed"] == 1
    assert result["failed"] == 0

    save_analysis.assert_called_once()

    store.add_article.assert_called_once()

    mark_indexed.assert_called_once_with(1)


@patch("backend.integration.pipeline.get_analysis")
@patch("backend.integration.pipeline.get_articles")
@patch("backend.integration.pipeline.initialize_database")
def test_skip_indexed_article(init, articles, get_analysis):

    articles.return_value = [make_article()]

    get_analysis.return_value = {
        "indexed": True
    }

    analyzer = Mock()
    store = Mock()
    store.collection.get.return_value = {"ids": ["rss-1"]}

    pipeline = ArticlePipeline(analyzer, store)

    result = pipeline.run()

    assert result["skipped"] == 1
    assert result["analyzed"] == 0

    analyzer.analyze.assert_not_called()
    store.add_article.assert_not_called()


@patch("backend.integration.pipeline.get_analysis")
@patch("backend.integration.pipeline.get_articles")
@patch("backend.integration.pipeline.initialize_database")
def test_analysis_failure(init, articles, get_analysis):

    articles.return_value = [make_article()]

    get_analysis.return_value = None

    analyzer = Mock()
    store = Mock()

    analyzer.analyze.side_effect = RuntimeError(
        "Gemini unavailable"
    )

    pipeline = ArticlePipeline(analyzer, store)

    result = pipeline.run()

    assert result["failed"] == 1
    assert result["indexed"] == 0

    store.add_article.assert_not_called()


@patch("backend.integration.pipeline.mark_indexed")
@patch("backend.integration.pipeline.get_analysis")
@patch("backend.integration.pipeline.get_articles")
@patch("backend.integration.pipeline.initialize_database")
def test_resume_indexing(
    init, articles, get_analysis, mark_indexed
):

    articles.return_value = [make_article()]

    get_analysis.return_value = {
        "category": "Intelligence artificielle",
        "indexed": False
    }

    analyzer = Mock()
    store = Mock()

    pipeline = ArticlePipeline(analyzer, store)

    result = pipeline.run()

    assert result["analyzed"] == 0
    assert result["indexed"] == 1

    analyzer.analyze.assert_not_called()

    mark_indexed.assert_called_once_with(1)
