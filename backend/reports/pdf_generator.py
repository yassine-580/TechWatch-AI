"""Génération de rapports PDF à partir des articles enregistrés."""

import logging
from datetime import datetime
from pathlib import Path
from typing import BinaryIO, Optional, Tuple
from uuid import uuid4
from xml.sax.saxutils import escape

from reportlab.lib import pagesizes
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from backend.database.database import get_articles, initialize_database


logger = logging.getLogger(__name__)

REPORTS_DIR = Path(__file__).resolve().parent / "generated"


def _article_text(value: Optional[str]) -> str:
    """Échappe le texte pour qu'il soit interprété comme du texte dans le PDF."""
    if not value:
        return "Non renseigné"

    return escape(value).replace("\r\n", "\n").replace("\r", "").replace("\n", "<br/>")


def _create_report_file(
    output_dir: Path,
    generated_at: datetime,
) -> Tuple[Path, BinaryIO]:
    """Crée un nouveau fichier sans jamais remplacer un rapport existant."""
    timestamp = generated_at.strftime("%Y%m%d_%H%M%S_%f")

    while True:
        filename = f"rapport_veille_{timestamp}_{uuid4().hex}.pdf"
        report_path = output_dir / filename
        try:
            return report_path, report_path.open("xb")
        except FileExistsError:
            continue


def generate_pdf_report(output_dir: Optional[Path] = None) -> Path:
    """Génère un PDF des articles stockés et retourne son chemin.

    Par défaut, le rapport est enregistré dans ``backend/reports/generated``.
    Un dossier de sortie peut être fourni, par exemple pour les tests.
    """
    report_path: Optional[Path] = None

    try:
        initialize_database()
        articles = get_articles()
        destination = output_dir or REPORTS_DIR
        destination.mkdir(parents=True, exist_ok=True)
        generated_at = datetime.now().astimezone()
        report_path, report_file = _create_report_file(destination, generated_at)

        styles = getSampleStyleSheet()
        article_title_style = ParagraphStyle(
            "ArticleTitle",
            parent=styles["Heading2"],
            spaceBefore=12,
            spaceAfter=6,
        )
        body_style = ParagraphStyle(
            "ArticleBody",
            parent=styles["BodyText"],
            leading=14,
            spaceAfter=6,
        )

        story = [
            Paragraph("Rapport de veille technologique", styles["Title"]),
            Paragraph(
                "Date de génération : "
                + escape(generated_at.strftime("%Y-%m-%d %H:%M:%S %Z")),
                body_style,
            ),
            Spacer(1, 0.2 * inch),
        ]

        if not articles:
            story.append(
                Paragraph("Aucun article n'est disponible pour ce rapport.", body_style)
            )
        else:
            for article in articles:
                story.extend(
                    [
                        Paragraph(_article_text(article.title), article_title_style),
                        Paragraph(
                            f"<b>Source :</b> {_article_text(article.source)}",
                            body_style,
                        ),
                        Paragraph(
                            f"<b>Date de publication :</b> "
                            f"{_article_text(article.published)}",
                            body_style,
                        ),
                    ]
                )

                link_text = escape(article.link)
                link_target = escape(article.link, {'"': "&quot;"})
                story.append(
                    Paragraph(
                        f'<b>Lien :</b> <link href="{link_target}" color="blue">'
                        f"{link_text}</link>",
                        body_style,
                    )
                )
                story.append(
                    Paragraph(
                        f"<b>Contenu :</b> {_article_text(article.content)}",
                        body_style,
                    )
                )
                story.append(Spacer(1, 0.1 * inch))

        with report_file:
            document = SimpleDocTemplate(
                report_file,
                pagesize=pagesizes.A4,
                title="Rapport de veille technologique",
                author="TechWatch AI",
                pageCompression=0,
            )
            document.build(story)

        logger.info(
            "Rapport PDF généré : %s (%d article(s)).",
            report_path,
            len(articles),
        )
        return report_path
    except Exception:
        logger.exception("Impossible de générer le rapport PDF.")
        if report_path is not None:
            try:
                report_path.unlink(missing_ok=True)
            except OSError:
                logger.exception("Impossible de supprimer le PDF incomplet : %s", report_path)
        raise
