from backend.ai.keywords import KeywordExtractor


def main():

    extractor = KeywordExtractor()

    title = "Intelligence artificielle et cybersecurite"

    content = """
    Les entreprises utilisent le machine learning
    pour detecter les anomalies informatiques.
    Ces technologies ameliorent la protection
    des donnees et la detection des cyberattaques.
    """

    keywords = extractor.extract(title, content)

    print("Mots-cles extraits :")

    for keyword in keywords:
        print("-", keyword)


if __name__ == "__main__":
    main()
