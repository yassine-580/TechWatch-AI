from backend.rag.vector_store import VectorStore


def main():

    store = VectorStore(
        path="data/chroma_demo"
    )

    articles = [
        {
            "article_id": "article-001",
            "title": "Intelligence artificielle et cybersecurite",
            "content": "Le machine learning permet de detecter les cyberattaques et les anomalies informatiques.",
            "category": "Cybersecurite"
        },
        {
            "article_id": "article-002",
            "title": "Les nouvelles architectures cloud",
            "content": "Le cloud computing facilite le deploiement des applications et la gestion des infrastructures.",
            "category": "Cloud Computing"
        },
        {
            "article_id": "article-003",
            "title": "Les innovations dans Python",
            "content": "Python offre de nouvelles fonctionnalites pour ameliorer le developpement logiciel.",
            "category": "Developpement logiciel"
        },
        {
            "article_id": "article-004",
            "title": "Protection des systemes informatiques",
            "content": "Les entreprises utilisent des outils de securite pour prevenir les intrusions et proteger leurs donnees.",
            "category": "Cybersecurite"
        }
    ]

    print("Indexation des articles...")

    for article in articles:

        store.add_article(**article)

        print("Article indexe :", article["title"])

    print("\nNombre d'articles :", store.count())

    query = "Comment proteger les entreprises contre les attaques informatiques ?"

    print("\nRecherche :", query)

    results = store.search(query, limit=3)

    print("\nResultats :")

    for i, article in enumerate(results, 1):

        print(f"\n{i}. {article['title']}")
        print("Categorie :", article["category"])
        print("Distance :", round(article["distance"], 4))


if __name__ == "__main__":
    main()
