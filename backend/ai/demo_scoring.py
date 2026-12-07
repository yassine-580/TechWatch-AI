from backend.ai.scoring import ArticleScorer


def main():

    scorer = ArticleScorer()

    title = "Nouvelle vulnerabilite critique"

    content = """
    Une faille de securite critique a ete decouverte
    dans un logiciel largement utilise.
    Une mise a jour est disponible pour corriger
    cette vulnerabilite et proteger les entreprises.
    """

    details = scorer.score_details(title, content)

    print("Titre :", title)
    print("\nEvaluation detaillee :")

    print("Pertinence technologique :", details["technology"], "/40")
    print("Importance :", details["importance"], "/30")
    print("Innovation :", details["innovation"], "/20")
    print("Utilite professionnelle :", details["professional"], "/10")

    print("\nScore total :", details["total"], "/100")


if __name__ == "__main__":
    main()
