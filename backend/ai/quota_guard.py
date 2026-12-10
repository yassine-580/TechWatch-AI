import os

from datetime import datetime, timezone, timedelta

from dotenv import load_dotenv
from sqlalchemy import Column, String
from sqlalchemy.dialects.sqlite import insert

from backend.database import database as db


class GeminiQuotaState(db.Base):

    __tablename__ = "gemini_quota_state"

    operation = Column(String, primary_key=True)
    blocked_until = Column(String, nullable=False)


def utc_now(now=None):

    if now is None:
        return datetime.now(timezone.utc)

    if not isinstance(now, datetime):
        raise ValueError("Date invalide.")

    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("Fuseau horaire obligatoire.")

    return now.astimezone(timezone.utc)


def get_cooldown_minutes():

    load_dotenv()

    value = int(
        os.getenv(
            "GEMINI_QUOTA_COOLDOWN_MINUTES",
            "60"
        )
    )

    if not 1 <= value <= 1440:
        raise ValueError(
            "Le delai doit etre entre 1 et 1440 minutes."
        )

    return value


def block_operation(operation, now=None):

    if not isinstance(operation, str) or not operation.strip():
        raise ValueError("Operation invalide.")

    now = utc_now(now)

    blocked_until = now + timedelta(
        minutes=get_cooldown_minutes()
    )

    db.initialize_database()

    with db.SessionLocal() as session:

        statement = insert(
            GeminiQuotaState
        ).values(
            operation=operation,
            blocked_until=blocked_until.isoformat()
        )

        statement = statement.on_conflict_do_update(
            index_elements=["operation"],
            set_={
                "blocked_until": blocked_until.isoformat()
            },
            where=(
                GeminiQuotaState.blocked_until
                < blocked_until.isoformat()
            )
        )

        session.execute(statement)
        session.commit()

        state = session.get(
            GeminiQuotaState, operation
        )

        return state.blocked_until


def get_active_blocks(now=None):

    now = utc_now(now)

    db.initialize_database()

    with db.SessionLocal() as session:

        states = session.query(
            GeminiQuotaState
        ).all()

        return {
            state.operation: state.blocked_until
            for state in states
            if datetime.fromisoformat(
                state.blocked_until
            ) > now
        }


def ensure_operation_available(operation, now=None):

    from backend.ai.exceptions import GeminiCooldownActive

    blocks = get_active_blocks(now=now)

    if operation in blocks:

        raise GeminiCooldownActive(
            operation=operation,
            blocked_until=blocks[operation]
        )
