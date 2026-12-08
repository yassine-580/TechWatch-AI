import os

from dotenv import load_dotenv


def read_int(name, default, minimum, maximum):

    raw = os.getenv(name, str(default))

    try:
        value = int(raw)

    except ValueError:
        raise ValueError(
            f"{name} doit etre un entier."
        )

    if not minimum <= value <= maximum:
        raise ValueError(
            f"{name} doit etre entre {minimum} et {maximum}."
        )

    return value


def read_bool(name, default):

    raw = os.getenv(
        name, str(default)
    ).strip().lower()

    if raw in ("true", "1", "yes"):
        return True

    if raw in ("false", "0", "no"):
        return False

    raise ValueError(
        f"{name} doit etre un booleen."
    )


def get_report_config():

    load_dotenv()

    return {
        "min_score": read_int(
            "REPORT_MIN_SCORE", 60, 0, 100
        ),
        "limit": read_int(
            "REPORT_MAX_ARTICLES", 10, 1, 100
        ),
        "lookback_days": read_int(
            "REPORT_LOOKBACK_DAYS", 7, 1, 365
        ),
        "exclude_sent": read_bool(
            "REPORT_EXCLUDE_SENT", True
        )
    }
