import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("Cle API Gemini introuvable.")

client = genai.Client(api_key=api_key)

print("Connexion a Gemini...")
print("Modeles disponibles :")

for model in client.models.list():
    if model.name:
        print(model.name)

print("Connexion reussie !")
