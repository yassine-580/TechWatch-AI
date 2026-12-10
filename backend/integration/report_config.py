"""Configuration du bulletin hebdomadaire."""

import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"

MAX_REPORT_ARTICLES = 10

VALID_DAYS_OF_WEEK = {
    "mon",
    "tue",
    "wed",
    "thu",
    "fri",
    "sat",
    "sun",
}


def _read_int(
    name: str,
    default: int,
    minimum: int,
    maximum: int,
) -> int:
    """Lit et valide une variable d'environnement entière."""

    raw = os.getenv(name, str(default)).strip()

    try:
        value = int(raw)

    except ValueError as error:
        raise ValueError(
            f"{name} doit être un entier."
        ) from error

    if not minimum <= value <= maximum:
        raise ValueError(
            f"{name} doit être compris entre "
            f"{minimum} et {maximum}."
        )

    return value


def _read_bool(name: str, default: bool) -> bool:
    """Lit et valide une variable d'environnement booléenne."""

    raw = os.getenv(
        name, str(default)
    ).strip().lower()

    if raw in {"true", "1", "yes"}:
        return True

    if raw in {"false", "0", "no"}:
        return False

    raise ValueError(
        f"{name} doit être un booléen."
    )


# Compatibilité avec les fonctions de la version précédente.
read_int = _read_int
read_bool = _read_bool


def get_report_config(
    *,
    load_environment: bool = True,
) -> dict[str, object]:
    """Charge les filtres et le calendrier du bulletin.

    Les variables d'environnement du système restent
    prioritaires sur les valeurs définies dans .env.
    """

    if load_environment:
        load_dotenv(
            dotenv_path=ENV_FILE,
            override=False,
        )

    day_of_week = (
        os.getenv(
            "REPORT_SCHEDULE_DAY_OF_WEEK", "mon"
        )
        .strip()
        .lower()
    )

    if day_of_week not in VALID_DAYS_OF_WEEK:
        raise ValueError(
            "REPORT_SCHEDULE_DAY_OF_WEEK doit être "
            "un jour de semaine valide."
        )

    return {
        "min_score": _read_int(
            "REPORT_MIN_SCORE",
            60,
            0,
            100,
        ),
        "limit": _read_int(
            "REPORT_MAX_ARTICLES",
            MAX_REPORT_ARTICLES,
            1,
            MAX_REPORT_ARTICLES,
        ),
        "lookback_days": _read_int(
            "REPORT_LOOKBACK_DAYS",
            7,
            1,
            365,
        ),
        "exclude_sent": _read_bool(
            "REPORT_EXCLUDE_SENT",
            True,
        ),
        "schedule_enabled": _read_bool(
            "REPORT_SCHEDULE_ENABLED",
            False,
        ),
        "schedule_day_of_week": day_of_week,
        "schedule_hour": _read_int(
            "REPORT_SCHEDULE_HOUR",
            8,
            0,
            23,
        ),
        "schedule_minute": _read_int(
            "REPORT_SCHEDULE_MINUTE",
            0,
            0,
            59,
        ),
    }
