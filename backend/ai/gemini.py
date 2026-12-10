import os
import time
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


class GeminiService:

    def __init__(self):

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError("Cle API Gemini introuvable.")

        self.model = os.getenv(
            "GEMINI_MODEL",
            "gemini-3.5-flash-lite"
        )

        self.client = genai.Client(api_key=api_key)

    def generate_text(self, prompt: str) -> str:

        if not prompt.strip():
            raise ValueError(
                "Le prompt ne doit pas etre vide."
            )

        max_attempts = 3

        for attempt in range(max_attempts):

            try:

                ensure_operation_available("generate_text")
                reserve_call("generate_text")

                response = self.client.models.generate_content(
                    model=self.model,
                    contents=prompt
                )

                if not response.text:
                    raise RuntimeError(
                        "Reponse Gemini vide."
                    )

                return response.text.strip()

            except errors.APIError as exc:

                if exc.code == 429:

                    logger.warning(
                        "Limite Gemini atteinte pendant la generation."
                    )

                    block_operation("generate_text")

                    raise GeminiQuotaExceeded(
                        operation="generate_text"
                    ) from exc

                if exc.code not in (500, 502, 503, 504):
                    raise

                if attempt == max_attempts - 1:
                    raise

                delay = 2 ** (attempt + 1)

                logger.warning(
                    "Gemini indisponible. Nouvelle tentative dans %s secondes.",
                    delay
                )

                time.sleep(delay)
