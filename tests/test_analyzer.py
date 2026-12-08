import pytest
from unittest.mock import Mock
from backend.ai.analyzer import ArticleAnalyzer


def test_complete_analysis():

    gemini = Mock()

    gemini.generate_text.side_effect = [
        "Resume de l'article.",
        "Cybersecurite",
        '["IA", "Securite", "Python"]',
        '{"technology": 35, "importance": 25, "innovation": 10, "professional": 8}'
    ]

    analyzer = ArticleAnalyzer(gemini=gemini)

    result = analyzer.analyze(
        "Article technologique",
        "Contenu de test."
    )

    assert result["title"] == "Article technologique"
    assert result["summary"] == "Resume de l'article."
    assert result["category"] == "Cybersecurite"
    assert result["keywords"] == ["IA", "Securite", "Python"]
    assert result["score"] == 78
    assert result["score_details"]["total"] == 78

    assert gemini.generate_text.call_count == 4


@pytest.mark.parametrize("title, content", [
    ("", "Contenu valide"),
    ("Titre valide", ""),
])
def test_invalid_article(title, content):

    gemini = Mock()

    analyzer = ArticleAnalyzer(gemini=gemini)

    with pytest.raises(ValueError):
        analyzer.analyze(title, content)

    gemini.generate_text.assert_not_called()


def test_gemini_failure():

    gemini = Mock()

    gemini.generate_text.side_effect = RuntimeError(
        "Service indisponible"
    )

    analyzer = ArticleAnalyzer(gemini=gemini)

    with pytest.raises(RuntimeError):
        analyzer.analyze("Titre", "Contenu")
