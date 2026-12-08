from backend.ai.summarizer import ArticleSummarizer


def main():

    summarizer = ArticleSummarizer()

    title = "Intelligence artificielle et cybersecurite"

    content = """
    Les entreprises utilisent de plus en plus
    l'intelligence artificielle pour detecter
    les menaces informatiques.

    Les systemes intelligents analysent les logs,
    identifient les comportements inhabituels
    et permettent de reduire le temps de detection.

    Cependant, la protection des donnees et
    la supervision humaine restent essentielles.
    """

    print("Titre de l'article :")
    print(title)

    print("\nAnalyse de l'article en cours...")

    summary = summarizer.summarize(title, content)

    print("\nResume genere :")
    print(summary)


if __name__ == "__main__":
    main()
