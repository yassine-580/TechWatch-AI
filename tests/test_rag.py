import pytest

from unittest.mock import Mock

from backend.rag.rag_engine import RAGEngine


def test_rag_answer():

    store = Mock()
    gemini = Mock()

    store.search.return_value = [
        {
            "id": "1",
            "title": "Cybersecurite",
            "category": "Cybersecurite",
            "content": "IA et detection des menaces.",
            "url": "https://example.com",
            "distance": 0.15
        }
    ]

    gemini.generate_text.return_value = (
        "L'IA permet de detecter les menaces. [1]"
    )

    rag = RAGEngine(
        vector_store=store,
        gemini=gemini
    )

    result = rag.ask("Comment detecter les menaces ?")

    assert result["answer"] == (
        "L'IA permet de detecter les menaces. [1]"
    )

    assert len(result["sources"]) == 1
    assert result["sources"][0]["id"] == "1"

    gemini.generate_text.assert_called_once()

    prompt = gemini.generate_text.call_args.args[0]

    assert "IA et detection des menaces." in prompt


def test_no_articles():

    store = Mock()
    gemini = Mock()

    store.search.return_value = []

    rag = RAGEngine(
        vector_store=store,
        gemini=gemini
    )

    result = rag.ask("Question de test")

    assert result["sources"] == []

    gemini.generate_text.assert_not_called()


def test_empty_question():

    store = Mock()
    gemini = Mock()

    rag = RAGEngine(
        vector_store=store,
        gemini=gemini
    )

    with pytest.raises(ValueError):
        rag.ask("")

    store.search.assert_not_called()


def test_invalid_limit():

    rag = RAGEngine(
        vector_store=Mock(),
        gemini=Mock()
    )

    with pytest.raises(ValueError):
        rag.ask("Question", limit=0)
