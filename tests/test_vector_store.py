from unittest.mock import Mock

from backend.rag import vector_store
from backend.rag.vector_store import VectorStore


def create_store(tmp_path):

    embedding = Mock()
    embedding.model = "test-model"
    embedding.embed.return_value = [0.1, 0.2, 0.3]

    return VectorStore(
        path=str(tmp_path),
        embedding_service=embedding
    )


def test_add_article(tmp_path):

    store = create_store(tmp_path)

    store.add_article(
        "1", "Python", "Developpement logiciel"
    )

    assert store.count() == 1


def test_no_duplicate(tmp_path):

    store = create_store(tmp_path)

    store.add_article("1", "Python", "Contenu")
    store.add_article("1", "Python", "Nouveau contenu")

    assert store.count() == 1


def test_search(tmp_path):

    store = create_store(tmp_path)

    store.add_article(
        "1", "Python", "Developpement logiciel"
    )

    results = store.search("Python")

    assert len(results) == 1
    assert results[0]["title"] == "Python"


def test_empty_collection(tmp_path):

    store = create_store(tmp_path)

    assert store.search("Python") == []


def test_delete_article(tmp_path):

    store = create_store(tmp_path)

    store.add_article("1", "Python", "Contenu")

    store.delete_article("1")

    assert store.count() == 0


def test_persistence(tmp_path):

    store = create_store(tmp_path)

    store.add_article("1", "Python", "Contenu")

    reopened = create_store(tmp_path)

    assert reopened.count() == 1


def test_relative_environment_path_is_resolved_from_project_root(
    monkeypatch, tmp_path
):
    project_root = tmp_path / "project"
    project_root.mkdir()
    monkeypatch.setattr(vector_store, "PROJECT_ROOT", project_root)
    monkeypatch.setenv("CHROMA_DB_PATH", "data/test_chroma")

    embedding = Mock()
    embedding.model = "test-model"

    store = VectorStore(embedding_service=embedding)

    assert store.path == str((project_root / "data/test_chroma").resolve())


def test_absolute_environment_path_is_preserved(monkeypatch, tmp_path):
    absolute_path = tmp_path / "absolute_chroma"
    monkeypatch.setenv("CHROMA_DB_PATH", str(absolute_path))

    embedding = Mock()
    embedding.model = "test-model"

    store = VectorStore(embedding_service=embedding)

    assert store.path == str(absolute_path)
