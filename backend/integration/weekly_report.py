
"""Orchestration du bulletin hebdomadaire.

L'envoi SMTP et l'écriture de l'historique SQLite ne forment pas une transaction
atomique. Un arrêt du processus après acceptation du message par SMTP mais avant
la validation SQLite peut donc entraîner un nouvel envoi au cycle suivant.

Le verrou fichier sérialise les exécutions qui partagent le même chemin SQLite.
Il est libéré automatiquement par le système si le processus s'arrête.
"""

import logging
import os
import threading
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Optional

from backend.database import database
from backend.database import sent_articles
from backend.integration import report_data
from backend.reports import email_sender, pdf_generator


logger = logging.getLogger(__name__)
_process_lock = threading.Lock()


class WeeklyReportAlreadyRunning(RuntimeError):
    """Un autre rapport est en cours dans ce processus ou sur cette base."""


class WeeklyReportPDFError(RuntimeError):
    """La sélection a réussi, mais la génération PDF a échoué."""


class WeeklyReportSMTPError(RuntimeError):
    """Le PDF existe, mais son envoi SMTP a échoué."""


class WeeklyReportAttachmentError(RuntimeError):
    """Le PDF a été généré, mais n'a pas pu être lu pour l'envoi."""


class WeeklyReportHistoryError(RuntimeError):
    """Le courriel est parti, mais l'historique SQLite n'a pas été validé."""

    def __init__(self, article_ids: tuple[int, ...]):
        self.article_ids = article_ids
        self.email_sent = True
        super().__init__(
            "Le courriel a été accepté par SMTP, mais l'historique des articles "
            "n'a pas été enregistré. Le bulletin n'est pas confirmé comme terminé."
        )


@dataclass(frozen=True)
class WeeklyReportResult:
    status: str
    article_ids: tuple[int, ...] = ()
    pdf_path: Optional[Path] = None


@contextmanager
def _exclusive_report_lock() -> Iterator[None]:
    """Empêche plusieurs bulletins simultanés pour une même base SQLite."""

    if not _process_lock.acquire(blocking=False):
        raise WeeklyReportAlreadyRunning(
            "Un bulletin hebdomadaire est déjà en cours."
        )

    handle = None
    lock_method = None
    file_lock_acquired = False

    try:
        database_path = Path(database.DATABASE_PATH)
        lock_path = database_path.with_name(
            f".{database_path.name}.weekly-report.lock"
        )

        # Ouverture du fichier de verrouillage.
        try:
            handle = lock_path.open("a+b")
        except OSError as error:
            logger.error(
                "Impossible d'ouvrir le verrou du bulletin (%s).",
                type(error).__name__,
            )
            raise RuntimeError(
                "Impossible de sécuriser l'exécution du bulletin."
            ) from None

        # Acquisition du verrou système.
        if os.name == "nt":
            import msvcrt

            try:
                handle.seek(0, os.SEEK_END)

                if handle.tell() == 0:
                    handle.write(b"\0")
                    handle.flush()

                handle.seek(0)
                msvcrt.locking(
                    handle.fileno(),
                    msvcrt.LK_NBLCK,
                    1,
                )
            except OSError:
                raise WeeklyReportAlreadyRunning(
                    "Un bulletin hebdomadaire est déjà en cours."
                ) from None

            lock_method = (msvcrt, msvcrt.LK_UNLCK)

        else:
            import fcntl

            try:
                fcntl.flock(
                    handle.fileno(),
                    fcntl.LOCK_EX | fcntl.LOCK_NB,
                )
            except OSError:
                raise WeeklyReportAlreadyRunning(
                    "Un bulletin hebdomadaire est déjà en cours."
                ) from None

            lock_method = (fcntl, fcntl.LOCK_UN)

        file_lock_acquired = True

        # L'exécution du bulletin est volontairement hors du bloc
        # de gestion des erreurs d'acquisition du verrou.
        yield

    finally:
        try:
            # Libération du verrou système.
            if handle is not None and file_lock_acquired:
                try:
                    if os.name == "nt":
                        handle.seek(0)
                        lock_method[0].locking(
                            handle.fileno(),
                            lock_method[1],
                            1,
                        )
                    else:
                        lock_method[0].flock(
                            handle.fileno(),
                            lock_method[1],
                        )

                except OSError:
                    logger.error(
                        "Impossible de libérer le verrou système du bulletin."
                    )

        finally:
            try:
                # La fermeture du fichier constitue une sécurité supplémentaire.
                if handle is not None:
                    try:
                        handle.close()
                    except OSError:
                        logger.error(
                            "Impossible de fermer le fichier de verrouillage."
                        )
            finally:
                # Toujours libérer le verrou du processus.
                _process_lock.release()


def run_weekly_report(
    output_dir: Optional[Path] = None,
) -> WeeklyReportResult:
    """Prépare, génère, envoie puis historise un bulletin hebdomadaire."""

    with _exclusive_report_lock():

        # 1. Sélection des articles éligibles.
        report = report_data.prepare_report_data()
        articles = report["articles"]

        if not articles:
            logger.info(
                "Aucun article éligible; aucun PDF ni courriel ne sera produit."
            )
            return WeeklyReportResult(status="empty")

        article_ids = tuple(article["id"] for article in articles)

        # 2. Génération du PDF.
        try:
            pdf_path = pdf_generator.generate_pdf_report(
                articles,
                output_dir=output_dir,
            )
        except Exception as error:
            logger.error(
                "Échec PDF du bulletin (%s).",
                type(error).__name__,
            )
            raise WeeklyReportPDFError(
                "La génération du PDF du bulletin a échoué."
            ) from None

        # 3. Envoi du courriel.
        try:
            email_sender.send_report_email(pdf_path)

        except email_sender.ReportAttachmentError as error:
            logger.error(
                "Échec de lecture du PDF pour envoi (%s).",
                type(error).__name__,
            )
            raise WeeklyReportAttachmentError(
                "Le PDF du bulletin n'a pas pu être joint au courriel."
            ) from None

        except Exception as error:
            logger.error(
                "Échec SMTP du bulletin (%s).",
                type(error).__name__,
            )
            raise WeeklyReportSMTPError(
                "L'envoi SMTP du bulletin a échoué."
            ) from None

        # 4. Enregistrement de l'historique après succès SMTP.
        try:
            sent_articles.mark_articles_as_sent(article_ids)

        except Exception as error:
            logger.error(
                "SMTP a accepté le bulletin, mais SQLite n'a pas enregistré "
                "les articles (%s).",
                type(error).__name__,
            )
            raise WeeklyReportHistoryError(article_ids) from None

        logger.info(
            "Bulletin hebdomadaire terminé (%d article(s)).",
            len(article_ids),
        )

        return WeeklyReportResult(
            status="sent",
            article_ids=article_ids,
            pdf_path=pdf_path,
        )
