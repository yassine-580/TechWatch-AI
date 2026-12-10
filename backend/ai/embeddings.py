import os
import logging
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import errors

from backend.ai.exceptions import GeminiQuotaExceeded
from backend.ai.quota_budget import reserve_call
from backend.ai.quota_guard import (
    ensure_operation_available,
    block_operation
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _load_project_env() -> None:
    load_dotenv(PROJECT_ROOT / ".env", override=False)


_load_project_env()

logger = logging.getLogger(__name__)


class EmbeddingService:

    def __init__(self):

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError("Cle API Gemini introuvable.")

        self.model = os.getenv(
            "GEMINI_EMBEDDING_MODEL",
            "gemini-embedding-001"
        )

        self.client = genai.Client(api_key=api_key)

    def embed(self, text: str) -> list[float]:

        if not text.strip():
            raise ValueError(
                "Le texte est obligatoire."
            )

        try:

            ensure_operation_available("embed")
            reserve_call("embed")

            response = self.client.models.embed_content(
                model=self.model,
                contents=text
            )

        except errors.APIError as exc:

            if exc.code == 429:

                logger.warning(
                    "Limite Gemini atteinte pendant la vectorisation."
                )

                block_operation("embed")

                raise GeminiQuotaExceeded(
                    operation="embed"
                ) from exc

            raise

        if not response.embeddings:
            raise RuntimeError(
                "Aucun embedding retourne."
            )

        values = response.embeddings[0].values

        if not values:
            raise RuntimeError("Vecteur vide.")

        return list(values)
