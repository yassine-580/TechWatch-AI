import os
from pathlib import Path
import chromadb

from backend.ai.embeddings import EmbeddingService


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class VectorStore:

    def __init__(self, path=None, embedding_service=None):

        self.embedding_service = (
            embedding_service or EmbeddingService()
        )

        configured_path = path or os.getenv("CHROMA_DB_PATH") or "data/chroma_db"
        configured_path = Path(configured_path)
        if configured_path.is_absolute():
            self.path = str(configured_path)
        else:
            self.path = str((PROJECT_ROOT / configured_path).resolve())

        self.client = chromadb.PersistentClient(
            path=self.path
        )

        self.collection = self.client.get_or_create_collection(
            name="techwatch_articles_v1",
            embedding_function=None,
            metadata={
                "hnsw:space": "cosine",
                "embedding_model": self.embedding_service.model
            }
        )

        if self.collection.metadata.get("embedding_model") != self.embedding_service.model:
            raise ValueError("Modele d'embedding incompatible avec la collection.")

    def add_article(
        self,
        article_id: str,
        title: str,
        content: str,
        category: str = "Autre",
        url: str = ""
    ):

        if not article_id.strip():
            raise ValueError("Identifiant obligatoire.")

        if not title.strip() or not content.strip():
            raise ValueError("Titre et contenu obligatoires.")

        text = f"{title}\n{content}"

        vector = self.embedding_service.embed(text)

        self.collection.upsert(
            ids=[article_id],
            embeddings=[vector],
            documents=[text],
            metadatas=[{
                "title": title,
                "category": category,
                "url": url
            }]
        )

    def search(self, query: str, limit: int = 5) -> list[dict]:

        if not query.strip():
            raise ValueError("La recherche est obligatoire.")

        if limit < 1:
            raise ValueError("La limite doit etre positive.")

        count = self.collection.count()

        if count == 0:
            return []

        vector = self.embedding_service.embed(query)

        results = self.collection.query(
            query_embeddings=[vector],
            n_results=min(limit, count),
            include=[
                "documents",
                "metadatas",
                "distances"
            ]
        )

        articles = []

        for i, article_id in enumerate(results["ids"][0]):

            metadata = results["metadatas"][0][i]

            articles.append({
                "id": article_id,
                "title": metadata["title"],
                "category": metadata["category"],
                "url": metadata["url"],
                "content": results["documents"][0][i],
                "distance": float(results["distances"][0][i])
            })

        return articles

    def count(self) -> int:

        return self.collection.count()

    def delete_article(self, article_id: str):

        self.collection.delete(ids=[article_id])
