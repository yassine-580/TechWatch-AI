
"""Génération de rapports PDF à partir des articles enregistrés."""

import logging
from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any, BinaryIO, Optional
from urllib.parse import urlsplit
from uuid import uuid4
from xml.sax.saxutils import escape

from reportlab.lib import colors, pagesizes
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)

logger = logging.getLogger(__name__)

REPORTS_DIR = Path(__file__).resolve().parent / "generated"


def _article_text(value: Any) -> str:
    """Échappe le texte pour qu'il soit interprété comme du texte dans le PDF."""

    if value is None or value == "":
        return "Non renseigné"

    text = str(value).strip()

    if not text:
        return "Non renseigné"

    return (
        escape(text)
        .replace("\r\n", "\n")
        .replace("\r", "")
        .replace("\n", "<br/>")
    )


def _safe_article_url(value: Any) -> Optional[str]:
    """Accepte uniquement les URL HTTP et HTTPS valides."""

    if not isinstance(value, str):
        return None

    url = value.strip()

    if not url or any(character.isspace() for character in url):
        return None

    try:
        parsed_url = urlsplit(url)

        if parsed_url.scheme.lower() not in ("http", "https"):
            return None

        if not parsed_url.hostname:
            return None

        # Vérifie également que le port éventuel est valide.
        _ = parsed_url.port

        return escape(url, {'"': "&quot;"})

    except ValueError:
        return None


def _create_report_file(
    output_dir: Path,
    generated_at: datetime,
) -> tuple[Path, BinaryIO]:
    """Crée un nouveau fichier sans remplacer un rapport existant."""

    timestamp = generated_at.strftime("%Y%m%d_%H%M%S_%f")

    while True:
        filename = f"rapport_veille_{timestamp}_{uuid4().hex}.pdf"
        report_path = output_dir / filename

        try:
            return report_path, report_path.open("xb")

        except FileExistsError:
            continue


def _draw_page_number(canvas: Any, document: Any) -> None:
    """Affiche le numéro de page en bas à droite."""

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
    articles: list[dict[str, Any]],
    article_title_style: ParagraphStyle,
    body_style: ParagraphStyle,
) -> list[Any]:
    """Construit le contenu PDF correspondant aux articles."""

    story: list[Any] = []

    if not articles:
        story.append(
            Paragraph(
                "Aucun article n'est disponible pour ce rapport.",
                body_style,
            )
        )
        return story

    for index, article in enumerate(articles):

        title = _article_text(article.get("title"))
        source = _article_text(article.get("source"))
        published = _article_text(article.get("published"))

        story.extend(
            [
                Paragraph(title, article_title_style),
                Paragraph(
                    f"<b>Source :</b> {source}",
                    body_style,
                ),
                Paragraph(
                    f"<b>Date de publication :</b> {published}",
                    body_style,
                ),
            ]
        )

        category = article.get("category")

        if category:
            story.append(
                Paragraph(
                    f"<b>Catégorie :</b> {_article_text(category)}",
                    body_style,
                )
            )

        score = article.get("score")

        if score is not None:
            story.append(
                Paragraph(
                    f"<b>Score :</b> {_article_text(score)}/100",
                    body_style,
                )
            )

        article_url = _safe_article_url(article.get("url"))

        if article_url:
            story.append(
                Paragraph(
                    f'<b>Lien :</b> <link href="{article_url}" color="blue">'
                    "Lire l'article</link>",
                    body_style,
                )
            )
        else:
            story.append(
                Paragraph(
                    "<b>Lien :</b> Non disponible",
                    body_style,
                )
            )

        summary = article.get("summary")

        if isinstance(summary, str) and summary.strip():
            content_label = "Résumé"
            content = summary
        else:
            content_label = "Contenu"
            content = article.get("content")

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


def generate_pdf_report(
    articles: Sequence[Mapping[str, Any]],
    output_dir: Optional[Path] = None,
) -> Path:
    """Génère un PDF des articles et résumés stockés, puis retourne son chemin.

    Par défaut, le rapport est enregistré dans backend/reports/generated.
    Un dossier de sortie peut être fourni, notamment pour les tests.
    """

    report_path: Optional[Path] = None
    report_file: Optional[BinaryIO] = None

    try:
        if (
            not isinstance(articles, Sequence)
            or isinstance(articles, (str, bytes))
        ):
            raise ValueError(
                "La liste d'articles du rapport est invalide."
            )

        # Construit une nouvelle liste afin de pouvoir la trier,
        # même lorsque les articles sont fournis dans un tuple.
        normalized_articles = [
            dict(article)
            for article in articles
            if isinstance(article, Mapping)
        ]

        normalized_articles.sort(
            key=lambda article: (
                article.get("id")
                if type(article.get("id")) is int
                else 0
            )
        )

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
            Paragraph(
                "Rapport de veille technologique",
                report_title_style,
            ),
            Paragraph(
                "Date de génération : "
                + escape(generated_at.strftime("%Y-%m-%d %H:%M:%S %Z")),
                body_style,
            ),
            Spacer(1, 0.2 * inch),
        ]

        story.extend(
            _get_article_story(
                normalized_articles,
                article_title_style,
                body_style,
            )
        )

        destination = Path(output_dir) if output_dir is not None else REPORTS_DIR

        destination.mkdir(
            parents=True,
            exist_ok=True,
        )

        report_path, report_file = _create_report_file(
            destination,
            generated_at,
        )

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
            len(normalized_articles),
        )

        return report_path

    except Exception:
        logger.exception(
            "Impossible de générer le rapport PDF."
        )

        if report_file is not None and not report_file.closed:
            report_file.close()

        if report_path is not None:
            try:
                report_path.unlink(missing_ok=True)

            except OSError:
                logger.exception(
                    "Impossible de supprimer le PDF incomplet : %s",
                    report_path,
                )

        raise
