import os

from dotenv import load_dotenv
from sqlalchemy import Column, String, Integer
from sqlalchemy.dialects.sqlite import insert

from backend.database import database as db
from backend.ai.quota_guard import utc_now
from backend.ai.exceptions import GeminiBudgetExceeded


class GeminiDailyUsage(db.Base):

    __tablename__ = "gemini_daily_usage"

    day = Column(String, primary_key=True)
    operation = Column(String, primary_key=True)
    calls = Column(Integer, nullable=False)


BUDGET_SETTINGS = {
    "generate_text": "GEMINI_DAILY_GENERATION_BUDGET",
    "embed": "GEMINI_DAILY_EMBEDDING_BUDGET"
}


def validate_operation(operation):

    if operation not in BUDGET_SETTINGS:
        raise ValueError("Operation Gemini invalide.")


def get_daily_budget(operation):

    validate_operation(operation)

    load_dotenv()

    limit = int(
        os.getenv(
            BUDGET_SETTINGS[operation],
            "100"
        )
    )

    if not 1 <= limit <= 1000000:

        raise ValueError(
            "Le budget journalier doit etre entre 1 et 1000000."
        )

    return limit


def reserve_call(operation, now=None):

    limit = get_daily_budget(operation)

    day = utc_now(now).date().isoformat()

    db.initialize_database()

    with db.SessionLocal() as session:

        try:

            statement = insert(
                GeminiDailyUsage
            ).values(
                day=day,
                operation=operation,
                calls=1
            )

            statement = statement.on_conflict_do_update(
                index_elements=["day", "operation"],
                set_={
                    "calls": GeminiDailyUsage.calls + 1
                },
                where=(
                    GeminiDailyUsage.calls < limit
                )
            )

            result = session.execute(statement)

            if result.rowcount != 1:

                raise GeminiBudgetExceeded(
                    operation
                )

            session.commit()

        except Exception:

            session.rollback()

            raise


def get_daily_usage(now=None):

    day = utc_now(now).date().isoformat()

    db.initialize_database()

    with db.SessionLocal() as session:

        rows = session.query(
            GeminiDailyUsage
        ).filter(
            GeminiDailyUsage.day == day
        ).all()

        counts = {
            row.operation: row.calls
            for row in rows
        }

    result = {}

    for operation in BUDGET_SETTINGS:

        limit = get_daily_budget(operation)

        used = counts.get(operation, 0)

        result[operation] = {
            "limit": limit,
            "used": used,
            "remaining": max(0, limit - used)
        }

    return {
        "day": day,
        "operations": result
    }
