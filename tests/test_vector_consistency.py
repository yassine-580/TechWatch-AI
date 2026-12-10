"""Regression tests for same-process vector consistency."""

from concurrent.futures import ThreadPoolExecutor

import pytest

from backend.rag.vector_store import VectorStore


class DeterministicEmbedding:

    model = "test-consistency-model"

    def embed(self, text):

        text = text.lower()

        if "python" in text:
            return [1.0, 0.0, 0.0]

        if "docker" in text:
            return [0.0, 1.0, 0.0]

        if "gemini" in text:
            return [0.0, 0.0, 1.0]

        raise ValueError("Unexpected test text.")


@pytest.fixture
def stores(tmp_path):

    path = str(tmp_path / "chroma")

    writer = VectorStore(
        path=path,
        embedding_service=DeterministicEmbedding(),
    )

    reader = VectorStore(
        path=path,
        embedding_service=DeterministicEmbedding(),
    )

    return writer, reader


def test_new_article_is_immediately_visible(stores):

    writer, reader = stores

    assert reader.count() == 0
    assert reader.search("Python") == []

    writer.add_article(
        "rss-1",
        "Python",
        "Python programming",
    )

    assert reader.count() == 1

    results = reader.search("Python", limit=1)

    assert len(results) == 1
    assert results[0]["id"] == "rss-1"
    assert abs(results[0]["distance"]) < 0.0001


def test_existing_reader_sees_new_vectors(stores):

    writer, reader = stores

    writer.add_article(
        "rss-1",
        "Python",
        "Python programming",
    )

    assert reader.search("Python")[0]["id"] == "rss-1"

    writer.add_article(
        "rss-2",
        "Docker",
        "Docker containers",
    )

    results = reader.search("Docker", limit=2)

    assert len(results) == 2
    assert results[0]["id"] == "rss-2"

    assert {item["id"] for item in results} == {
        "rss-1",
        "rss-2",
    }


def test_search_from_another_thread(stores):

    writer, reader = stores

    writer.add_article(
        "rss-1",
        "Python",
        "Python programming",
    )

    with ThreadPoolExecutor(max_workers=1) as executor:

        future = executor.submit(
            writer.add_article,
            "rss-2",
            "Docker",
            "Docker containers",
        )

        future.result(timeout=30)

    results = reader.search("Docker", limit=2)

    assert len(results) == 2
    assert results[0]["id"] == "rss-2"


def test_upsert_is_visible_without_reopening(stores):

    writer, reader = stores

    writer.add_article(
        "rss-1",
        "Python",
        "Python programming",
    )

    assert reader.search("Python")[0]["id"] == "rss-1"

    writer.add_article(
        "rss-1",
        "Gemini",
        "Gemini artificial intelligence",
    )

    results = reader.search("Gemini", limit=1)

    assert reader.count() == 1
    assert results[0]["id"] == "rss-1"
    assert results[0]["title"] == "Gemini"
    assert abs(results[0]["distance"]) < 0.0001


def test_deletion_is_visible_without_reopening(stores):

    writer, reader = stores

    writer.add_article(
        "rss-1",
        "Python",
        "Python programming",
    )

    writer.add_article(
        "rss-2",
        "Docker",
        "Docker containers",
    )

    assert len(reader.search("Docker")) == 2

    writer.delete_article("rss-2")

    results = reader.search("Python")

    assert reader.count() == 1
    assert len(results) == 1
    assert results[0]["id"] == "rss-1"
