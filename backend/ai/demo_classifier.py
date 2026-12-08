from backend.ai.classifier import ArticleClassifier


def main():

    classifier = ArticleClassifier()

    title = "Une nouvelle faille de securite informatique"

    content = """
    Des chercheurs ont decouvert une vulnerabilite
    critique dans un logiciel.

    Une mise a jour de securite est disponible
    pour proteger les utilisateurs contre les attaques.
    """

    category = classifier.classify(title, content)

    print("Titre :", title)
    print("Categorie :", category)


if __name__ == "__main__":
    main()
