from backend.ai.gemini import GeminiService


def main():
    gemini = GeminiService()

    prompt = """
    Explique en trois phrases ce qu'est
    la veille technologique et son importance
    pour les entreprises.
    Reponds en francais.
    """

    print("Generation de la reponse...")
    result = gemini.generate_text(prompt)

    print("\nReponse Gemini :")
    print(result)


if __name__ == "__main__":
    main()
