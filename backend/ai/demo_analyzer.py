import json
from backend.ai.analyzer import ArticleAnalyzer


def main():

    analyzer = ArticleAnalyzer()

    title = "Intelligence artificielle et cybersecurite"

    content = """
    Les entreprises utilisent le machine learning
    pour detecter les menaces informatiques.

    Ces technologies permettent d'analyser les logs,
    de detecter les anomalies et de reduire le temps
    de reaction face aux cyberattaques.

    La protection des donnees et la supervision
    humaine restent essentielles.
    """

    print("Analyse complete de l'article...")

    result = analyzer.analyze(title, content)

    print("\nResultat de l'analyse :")

    print(json.dumps(
        result,
        indent=4,
        ensure_ascii=False
    ))


if __name__ == "__main__":
    main()
