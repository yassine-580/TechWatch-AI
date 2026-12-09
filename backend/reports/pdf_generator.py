"""Génération de rapports PDF à partir des articles enregistrés."""

import logging
from datetime import datetime
from pathlib import Path
from typing import Any, BinaryIO, Dict, List, Optional, Tuple
from uuid import uuid4
from xml.sax.saxutils import escape

from reportlab.lib import colors, pagesizes
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer

from backend.database.catalog import get_catalog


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


def _draw_page_number(canvas: Any, document: Any) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 9)
    canvas.setFillColor(colors.HexColor("#607D8B"))
    canvas.drawRightString(
        pagesizes.A4[0] - document.rightMargin,
        0.45 * inch,
        f"Page {document.page}",
    )
    canvas.restoreState()


def _get_article_story(
    articles: List[Dict[str, Any]],
    article_title_style: ParagraphStyle,
    body_style: ParagraphStyle,
) -> List[Any]:
    story: List[Any] = []

    if not articles:
        story.append(
            Paragraph("Aucun article n'est disponible pour ce rapport.", body_style)
        )
        return story

    for index, article in enumerate(articles):
        story.extend(
            [
                Paragraph(_article_text(article["title"]), article_title_style),
                Paragraph(
                    f"<b>Source :</b> {_article_text(article['source'])}",
                    body_style,
                ),
                Paragraph(
                    f"<b>Date de publication :</b> "
                    f"{_article_text(article['published'])}",
                    body_style,
                ),
            ]
        )

        if article["category"]:
            story.append(
                Paragraph(
                    f"<b>Catégorie :</b> {_article_text(article['category'])}",
                    body_style,
                )
            )
        if article["score"] is not None:
            story.append(
                Paragraph(f"<b>Score :</b> {article['score']}/100", body_style)
            )

        link_target = escape(article["url"], {'"': "&quot;"})
        story.append(
            Paragraph(
                f'<b>Lien :</b> <link href="{link_target}" color="blue">'
                "Lire l'article</link>",
                body_style,
            )
        )

        summary = article["summary"]
        if isinstance(summary, str) and summary.strip():
            content_label = "Résumé"
            content = summary
        else:
            content_label = "Contenu"
            content = article["content"]

        story.append(
            Paragraph(
                f"<b>{content_label} :</b> {_article_text(content)}",
                body_style,
            )
        )
        if index < len(articles) - 1:
            story.append(
                HRFlowable(
                    width="100%",
                    thickness=0.5,
                    color=colors.HexColor("#CFD8DC"),
                    spaceBefore=8,
                    spaceAfter=4,
                )
            )

    return story


def generate_pdf_report(output_dir: Optional[Path] = None) -> Path:
    """Génère un PDF des articles et résumés stockés, puis retourne son chemin.

    Par défaut, le rapport est enregistré dans ``backend/reports/generated``.
    Un dossier de sortie peut être fourni, par exemple pour les tests.
    """
    report_path: Optional[Path] = None
    report_file: Optional[BinaryIO] = None

    try:
        catalog = get_catalog()
        articles = sorted(catalog["articles"], key=lambda article: article["id"])
        generated_at = datetime.now().astimezone()

        styles = getSampleStyleSheet()
        report_title_style = ParagraphStyle(
            "ReportTitle",
            parent=styles["Title"],
            textColor=colors.HexColor("#183B56"),
            alignment=TA_CENTER,
            spaceAfter=8,
        )
        article_title_style = ParagraphStyle(
            "ArticleTitle",
            parent=styles["Heading2"],
            spaceBefore=12,
            spaceAfter=6,
            keepWithNext=True,
            textColor=colors.HexColor("#183B56"),
        )
        body_style = ParagraphStyle(
            "ArticleBody",
            parent=styles["BodyText"],
            fontSize=9.5,
            leading=13,
            spaceAfter=6,
        )

        story = [
            Paragraph("Rapport de veille technologique", report_title_style),
            Paragraph(
                "Date de génération : "
                + escape(generated_at.strftime("%Y-%m-%d %H:%M:%S %Z")),
                body_style,
            ),
            Spacer(1, 0.2 * inch),
        ]
        story.extend(
            _get_article_story(articles, article_title_style, body_style)
        )

        destination = output_dir or REPORTS_DIR
        destination.mkdir(parents=True, exist_ok=True)
        report_path, report_file = _create_report_file(destination, generated_at)
        with report_file:
            document = SimpleDocTemplate(
                report_file,
                pagesize=pagesizes.A4,
                title="Rapport de veille technologique",
                author="TechWatch AI",
                leftMargin=0.75 * inch,
                rightMargin=0.75 * inch,
                topMargin=0.7 * inch,
                bottomMargin=0.75 * inch,
                pageCompression=0,
            )
            document.build(
                story,
                onFirstPage=_draw_page_number,
                onLaterPages=_draw_page_number,
            )

        logger.info(
            "Rapport PDF généré : %s (%d article(s)).",
            report_path,
            len(articles),
        )
        return report_path
    except Exception:
        logger.exception("Impossible de générer le rapport PDF.")
        if report_file is not None and not report_file.closed:
            report_file.close()
        if report_path is not None:
            try:
                report_path.unlink(missing_ok=True)
            except OSError:
                logger.exception("Impossible de supprimer le PDF incomplet : %s", report_path)
        raise
