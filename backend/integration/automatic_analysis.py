import logging
import os
from pathlib import Path

from dotenv import load_dotenv

from backend.integration.pipeline import ArticlePipeline
from backend.ai.quota_budget import get_daily_usage
from backend.ai.quota_guard import (
    get_active_blocks,
    block_operation
)


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"



def get_auto_analysis_enabled(
    *, load_environment=True
):
    """Read and validate automatic AI activation."""

    if load_environment:
        load_dotenv(
            dotenv_path=ENV_FILE,
            override=False,
        )

    value = os.getenv(
        "AI_AUTO_ANALYSIS_ENABLED",
        "false",
    ).strip().lower()

    if value in {"true", "1", "yes"}:
        return True

    if value in {"false", "0", "no"}:
        return False

    raise ValueError(
        "AI_AUTO_ANALYSIS_ENABLED must be "
        "true, false, 1, 0, yes or no."
    )


def get_auto_analysis_limit():

    load_dotenv()

    limit = int(
        os.getenv("AI_ANALYSIS_LIMIT", "3")
    )

    if not 1 <= limit <= 100:
        raise ValueError(
            "La limite IA doit etre entre 1 et 100."
        )

    return limit


def run_automatic_analysis(pipeline=None):

    limit = get_auto_analysis_limit()

    active_blocks = get_active_blocks()

    if active_blocks:

        logger.warning(
            "Cycle IA reporte : blocage Gemini actif."
        )

        return {
            "total_articles": None,
            "processed": 0,
            "analyzed": 0,
            "indexed": 0,
            "skipped": 0,
            "failed": 0,
            "quota_exceeded": True,
            "quota_operation": None,
            "budget_exceeded": False,
            "budget_operation": None,
            "budget_blocked_operations": [],
            "cooldown_active": True,
            "blocked_operations": active_blocks
        }

    usage = get_daily_usage()

    exhausted_operations = [
        operation
        for operation, details
        in usage["operations"].items()
        if details["remaining"] == 0
    ]

    if exhausted_operations:

        logger.warning(
            "Cycle IA reporte : budget journalier epuise."
        )

        return {
            "total_articles": None,
            "processed": 0,
            "analyzed": 0,
            "indexed": 0,
            "skipped": 0,
            "failed": 0,
            "quota_exceeded": False,
            "quota_operation": None,
            "budget_exceeded": True,
            "budget_operation": exhausted_operations[0],
            "cooldown_active": False,
            "blocked_operations": {},
            "budget_blocked_operations": exhausted_operations
        }

    logger.info(
        "Demarrage du cycle IA automatique. Limite : %s",
        limit
    )

    if pipeline is None:
        pipeline = ArticlePipeline()

    result = pipeline.run(limit=limit)

    result.setdefault("budget_exceeded", False)
    result.setdefault("budget_operation", None)

    result["budget_blocked_operations"] = (
        [result["budget_operation"]]
        if result["budget_exceeded"]
        and result["budget_operation"]
        else []
    )

    result["cooldown_active"] = False
    result["blocked_operations"] = {}

    if result.get("quota_exceeded"):

        operation = (
            result.get("quota_operation")
            or "unknown"
        )

        active_blocks = get_active_blocks()

        blocked_until = active_blocks.get(operation)

        if blocked_until is None:

            blocked_until = block_operation(
                operation
            )

        result["cooldown_active"] = True

        result["blocked_operations"] = {
            operation: blocked_until
        }

        logger.warning(
            "Cycle IA bloque jusqu'au %s",
            blocked_until
        )

    logger.info(
        "Cycle IA termine : analyses=%s, indexes=%s, echecs=%s",
        result["analyzed"],
        result["indexed"],
        result["failed"]
    )

    return result
