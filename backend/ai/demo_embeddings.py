from backend.ai.embeddings import EmbeddingService


def main():

    service = EmbeddingService()

    text = """
    L'intelligence artificielle permet de detecter
    les menaces informatiques et les cyberattaques.
    """

    print("Modele :", service.model)
    print("Generation de l'embedding...")

    vector = service.embed(text)

    print("Embedding genere avec succes.")
    print("Dimension du vecteur :", len(vector))
    print("10 premieres valeurs :", vector[:10])


if __name__ == "__main__":
    main()
