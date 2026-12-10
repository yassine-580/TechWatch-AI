"""Planification périodique de la collecte des flux RSS."""

import logging
import os
from dataclasses import dataclass
from pathlib import Path
from threading import RLock
from typing import Dict, Optional, Tuple

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from dotenv import dotenv_values, load_dotenv

from backend.collection.ingestion_service import collect_and_store_articles
from backend.integration.automatic_analysis import (
    get_auto_analysis_enabled,
    run_automatic_analysis,
)
from backend.integration.report_config import get_report_config
from backend.integration.weekly_report import run_weekly_report


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
_scheduler: Optional[BackgroundScheduler] = None
_scheduler_lock = RLock()


@dataclass(frozen=True)
class SchedulerConfig:
    """Réglages de planification lus depuis l'environnement ou le fichier .env."""

    feed_urls: Tuple[str, ...]
    interval_minutes: int
    report_enabled: bool = False
    report_day_of_week: str = "mon"
    report_hour: int = 8
    report_minute: int = 0
    ai_auto_analysis_enabled: bool = False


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

    report_config = get_report_config(load_environment=False)
    return SchedulerConfig(
        feed_urls=feed_urls,
        interval_minutes=interval_minutes,
        report_enabled=report_config["schedule_enabled"],
        report_day_of_week=report_config["schedule_day_of_week"],
        report_hour=report_config["schedule_hour"],
        report_minute=report_config["schedule_minute"],
        ai_auto_analysis_enabled=get_auto_analysis_enabled(
            load_environment=False,
        ),
    )


def run_scheduled_collection(
    feed_urls: Tuple[str, ...],
    ai_auto_analysis_enabled: bool = False,
) -> Dict[str, int]:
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
    if ai_auto_analysis_enabled:
        logger.info("Starting scheduled automatic AI analysis.")

        try:
            ai_result = run_automatic_analysis()

            logger.info(
                "Scheduled AI cycle: processed=%s, "
                "analyzed=%s, indexed=%s, failed=%s, "
                "quota_exceeded=%s, budget_exceeded=%s",
                ai_result.get("processed", 0),
                ai_result.get("analyzed", 0),
                ai_result.get("indexed", 0),
                ai_result.get("failed", 0),
                ai_result.get("quota_exceeded", False),
                ai_result.get("budget_exceeded", False),
            )

        except Exception:
            logger.error(
                "Scheduled AI analysis failed. "
                "RSS ingestion results are preserved."
            )

    return result


def run_scheduled_weekly_report():
    """Exécute le workflow hebdomadaire; les erreurs remontent à APScheduler."""
    result = run_weekly_report()
    logger.info(
        "Tâche hebdomadaire terminée : état=%s, articles=%d.",
        result.status,
        len(result.article_ids),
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
        if not config.feed_urls and not config.report_enabled:
            logger.warning(
                "RSS_FEED_URLS n'est pas configuré; le planificateur RSS ne démarre pas."
            )
            return None

        scheduler = BackgroundScheduler(timezone="UTC")
        try:
            if config.feed_urls:
                scheduler.add_job(
                    run_scheduled_collection,
                    trigger="interval",
                    minutes=config.interval_minutes,
                    args=[
                        config.feed_urls,
                        config.ai_auto_analysis_enabled,
                    ],
                    id="rss_collection",
                    replace_existing=True,
                    max_instances=1,
                    coalesce=True,
                )
            if config.report_enabled:
                scheduler.add_job(
                    run_scheduled_weekly_report,
                    trigger=CronTrigger(
                        day_of_week=config.report_day_of_week,
                        hour=config.report_hour,
                        minute=config.report_minute,
                        timezone="UTC",
                    ),
                    id="weekly_report",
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
            "Automatic AI analysis enabled: %s",
            config.ai_auto_analysis_enabled,
        )
        if config.report_enabled:
            logger.info(
                "Reporting hebdomadaire planifié : %s à %02d:%02d UTC.",
                config.report_day_of_week,
                config.report_hour,
                config.report_minute,
            )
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
