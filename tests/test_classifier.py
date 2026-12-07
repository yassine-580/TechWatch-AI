import pytest
from unittest.mock import Mock
from backend.ai.classifier import ArticleClassifier


def test_classify_success():
    gemini = Mock()
    gemini.generate_text.return_value = "Cybersecurite"

    classifier = ArticleClassifier(gemini=gemini)

    result = classifier.classify(
        "Faille informatique",
        "Une vulnerabilite critique a ete detectee."
    )

    assert result == "Cybersecurite"


def test_classify_case_insensitive():
    gemini = Mock()
    gemini.generate_text.return_value = "cybersecurite"

    classifier = ArticleClassifier(gemini=gemini)

    assert classifier.classify(
        "Titre", "Contenu"
    ) == "Cybersecurite"


def test_unknown_category():
    gemini = Mock()
    gemini.generate_text.return_value = "Categorie inconnue"

    classifier = ArticleClassifier(gemini=gemini)

    assert classifier.classify(
        "Titre", "Contenu"
    ) == "Autre"


@pytest.mark.parametrize("title, content", [
    ("", "Contenu valide"),
    ("Titre valide", ""),
])
def test_invalid_article(title, content):
    gemini = Mock()
    classifier = ArticleClassifier(gemini=gemini)

    with pytest.raises(ValueError):
        classifier.classify(title, content)

    gemini.generate_text.assert_not_called()
