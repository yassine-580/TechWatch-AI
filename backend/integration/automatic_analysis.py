import logging
import os

from dotenv import load_dotenv

from backend.integration.pipeline import ArticlePipeline


logger = logging.getLogger(__name__)


def get_auto_analysis_limit():

    load_dotenv()

    raw_limit = os.getenv(
        "AI_ANALYSIS_LIMIT", "3"
    )

    try:

        limit = int(raw_limit)

    except ValueError:

        raise ValueError(
            "AI_ANALYSIS_LIMIT doit etre un entier."
        )

    if not 1 <= limit <= 100:

        raise ValueError(
            "AI_ANALYSIS_LIMIT doit etre entre 1 et 100."
        )

    return limit


def run_automatic_analysis(pipeline=None):

    limit = get_auto_analysis_limit()

    logger.info(
        "Demarrage du traitement automatique IA : limite=%s",
        limit
    )

    if pipeline is None:

        pipeline = ArticlePipeline()

    result = pipeline.run(limit=limit)

    logger.info(
        "Traitement IA termine : analyses=%s, indexes=%s, erreurs=%s",
        result["analyzed"],
        result["indexed"],
        result["failed"]
    )

    return result
