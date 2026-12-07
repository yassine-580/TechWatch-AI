import pytest
from unittest.mock import Mock
from backend.ai.summarizer import ArticleSummarizer


def test_summarize_success():
    gemini = Mock()
    gemini.generate_text.return_value = "Resume de test."

    summarizer = ArticleSummarizer(gemini=gemini)

    result = summarizer.summarize(
        "Intelligence artificielle",
        "Un article sur les nouvelles technologies."
    )

    assert result == "Resume de test."
    gemini.generate_text.assert_called_once()


def test_empty_title():
    gemini = Mock()
    summarizer = ArticleSummarizer(gemini=gemini)

    with pytest.raises(ValueError):
        summarizer.summarize("", "Contenu valide.")

    gemini.generate_text.assert_not_called()


def test_empty_content():
    gemini = Mock()
    summarizer = ArticleSummarizer(gemini=gemini)

    with pytest.raises(ValueError):
        summarizer.summarize("Titre valide", "")

    gemini.generate_text.assert_not_called()
