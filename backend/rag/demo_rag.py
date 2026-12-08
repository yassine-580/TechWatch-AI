from backend.rag.rag_engine import RAGEngine
from backend.rag.vector_store import VectorStore


def main():

    store = VectorStore(
        path="data/chroma_demo"
    )

    rag = RAGEngine(vector_store=store)

    print("=" * 50)
    print("TECHWATCH AI - Assistant intelligent")
    print("=" * 50)

    print("Articles disponibles :", store.count())

    question = (
        "Comment l'intelligence artificielle "
        "aide-t-elle les entreprises a se proteger "
        "contre les cyberattaques ?"
    )

    print("\nQuestion :", question)

    print("\nRecherche et generation...")

    result = rag.ask(question)

    print("\nReponse :")
    print(result["answer"])

    print("\nSources recuperees :")

    for source in result["sources"]:

        print(
            f"[{source['number']}] "
            f"{source['title']}"
        )

        print("Distance :", round(source["distance"], 4))


if __name__ == "__main__":
    main()
