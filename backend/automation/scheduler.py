"""Planification périodique de la collecte des flux RSS."""

import logging
import os
from dataclasses import dataclass
from pathlib import Path
from threading import RLock
from typing import Dict, Optional, Tuple

from apscheduler.schedulers.background import BackgroundScheduler
from dotenv import dotenv_values, load_dotenv

from backend.collection.ingestion_service import collect_and_store_articles


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
_scheduler: Optional[BackgroundScheduler] = None
_scheduler_lock = RLock()


@dataclass(frozen=True)
class SchedulerConfig:
    """Réglages de planification lus depuis l'environnement ou le fichier .env."""

    feed_urls: Tuple[str, ...]
    interval_minutes: int


def get_scheduler_config() -> SchedulerConfig:
    """Lit RSS_FEED_URLS et RSS_COLLECTION_INTERVAL_MINUTES.

    RSS_FEED_URLS est une liste d'URL séparées par des virgules. Aucune URL
    n'est ajoutée par défaut; sans flux, le planificateur ne démarre pas.
    """
    dotenv_path = PROJECT_ROOT / ".env"
    load_dotenv(dotenv_path)
    dotenv_config = dotenv_values(dotenv_path)

    feed_urls_value = os.getenv("RSS_FEED_URLS", "").strip()
    if not feed_urls_value:
        feed_urls_value = dotenv_config.get("RSS_FEED_URLS") or ""
    feed_urls = tuple(
        feed_url.strip()
        for feed_url in feed_urls_value.split(",")
        if feed_url.strip()
    )
    interval_value = os.getenv("RSS_COLLECTION_INTERVAL_MINUTES", "").strip()
    if not interval_value:
        interval_value = (
            dotenv_config.get("RSS_COLLECTION_INTERVAL_MINUTES") or "60"
        ).strip()

    try:
        interval_minutes = int(interval_value)
    except ValueError as exc:
        raise ValueError(
            "RSS_COLLECTION_INTERVAL_MINUTES doit être un nombre entier."
        ) from exc

    if interval_minutes <= 0:
        raise ValueError("RSS_COLLECTION_INTERVAL_MINUTES doit être supérieur à 0.")

    return SchedulerConfig(
        feed_urls=feed_urls,
        interval_minutes=interval_minutes,
    )


def run_scheduled_collection(feed_urls: Tuple[str, ...]) -> Dict[str, int]:
    """Exécute une collecte planifiée et journalise son résultat."""
    logger.info("Démarrage de la collecte planifiée (%d flux).", len(feed_urls))
    try:
        result = collect_and_store_articles(feed_urls)
    except Exception:
        logger.exception("Échec de la collecte RSS planifiée.")
        raise

    logger.info(
        "Collecte planifiée terminée : %d articles collectés, %d enregistrés.",
        result["collected_count"],
        result["stored_count"],
    )
    return result


def start_scheduler() -> Optional[BackgroundScheduler]:
    """Démarre un unique planificateur si des URL de flux sont configurées."""
    global _scheduler

    with _scheduler_lock:
        if _scheduler is not None and _scheduler.running:
            logger.info("Le planificateur RSS est déjà démarré.")
            return _scheduler

        config = get_scheduler_config()
        if not config.feed_urls:
            logger.warning(
                "RSS_FEED_URLS n'est pas configuré; le planificateur RSS ne démarre pas."
            )
            return None

        scheduler = BackgroundScheduler()
        try:
            scheduler.add_job(
                run_scheduled_collection,
                trigger="interval",
                minutes=config.interval_minutes,
                args=[config.feed_urls],
                id="rss_collection",
                replace_existing=True,
                max_instances=1,
                coalesce=True,
            )
            scheduler.start()
        except Exception:
            logger.exception("Impossible de démarrer le planificateur RSS.")
            raise

        _scheduler = scheduler
        logger.info(
            "Planificateur RSS démarré : %d flux, intervalle de %d minute(s).",
            len(config.feed_urls),
            config.interval_minutes,
        )
        return _scheduler


def stop_scheduler() -> None:
    """Arrête proprement le planificateur s'il est actif."""
    global _scheduler

    with _scheduler_lock:
        if _scheduler is None:
            return

        scheduler = _scheduler
        try:
            if scheduler.running:
                scheduler.shutdown(wait=True)
                logger.info("Planificateur RSS arrêté.")
        except Exception:
            logger.exception("Erreur lors de l'arrêt du planificateur RSS.")
            raise
        finally:
            _scheduler = None
