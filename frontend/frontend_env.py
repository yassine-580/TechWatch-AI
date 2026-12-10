"""Chargement des réglages d'environnement du frontend."""

import os
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_API_URL = "http://127.0.0.1:8000/api/ai"


def get_api_url() -> str:
    """Charge TECHWATCH_API_URL depuis le .env du projet sans écraser l'environnement."""
    load_dotenv(PROJECT_ROOT / ".env", override=False)
    api_url = os.getenv("TECHWATCH_API_URL", DEFAULT_API_URL).strip()
    if not api_url.strip():
        raise ValueError("TECHWATCH_API_URL ne peut pas être vide.")
    try:
        parsed = urlsplit(api_url)
        _ = parsed.port
    except ValueError:
        raise ValueError("TECHWATCH_API_URL doit être une URL HTTP valide.") from None
    if (
        parsed.scheme.lower() not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("TECHWATCH_API_URL doit être une URL HTTP valide.")
    return api_url.rstrip("/")
