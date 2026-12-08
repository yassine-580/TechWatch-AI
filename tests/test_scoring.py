import pytest
from unittest.mock import Mock
from backend.ai.scoring import ArticleScorer


def test_score_success():
    gemini = Mock()
    gemini.generate_text.return_value = """
    {
        "technology": 35,
        "importance": 25,
        "innovation": 15,
        "professional": 8
    }
    """

    scorer = ArticleScorer(gemini=gemini)

    assert scorer.score("Titre", "Contenu") == 83


def test_maximum_score():
    gemini = Mock()
    gemini.generate_text.return_value = """
    {
        "technology": 40,
        "importance": 30,
        "innovation": 20,
        "professional": 10
    }
    """

    scorer = ArticleScorer(gemini=gemini)

    assert scorer.score("Titre", "Contenu") == 100


@pytest.mark.parametrize("response", [
    "invalide",
    "{}",
    '{"technology": 50}',
    '{"technology": -1}',
    '{"technology": true}',
])
def test_invalid_score(response):
    gemini = Mock()
    gemini.generate_text.return_value = response

    scorer = ArticleScorer(gemini=gemini)

    with pytest.raises(ValueError):
        scorer.score("Titre", "Contenu")
