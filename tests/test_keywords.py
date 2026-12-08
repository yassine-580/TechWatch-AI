import pytest
from unittest.mock import Mock
from backend.ai.keywords import KeywordExtractor


def test_extract_success():
    gemini = Mock()
    gemini.generate_text.return_value = '["IA", "Cloud", "Python"]'

    extractor = KeywordExtractor(gemini=gemini)

    assert extractor.extract("Titre", "Contenu") == [
        "IA", "Cloud", "Python"
    ]


def test_remove_duplicates():
    gemini = Mock()
    gemini.generate_text.return_value = '["IA", "ia", "Cloud", "Python"]'

    extractor = KeywordExtractor(gemini=gemini)

    assert extractor.extract("Titre", "Contenu") == [
        "IA", "Cloud", "Python"
    ]


@pytest.mark.parametrize("response", [
    "JSON invalide",
    '{"keyword": "IA"}',
    '["IA"]',
])
def test_invalid_response(response):
    gemini = Mock()
    gemini.generate_text.return_value = response

    extractor = KeywordExtractor(gemini=gemini)

    with pytest.raises(ValueError):
        extractor.extract("Titre", "Contenu")
