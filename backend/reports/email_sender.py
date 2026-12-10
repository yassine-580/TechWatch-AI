
"""Envoi sécurisé des rapports PDF par e-mail."""

import logging
import os
import smtplib
import ssl
from dataclasses import dataclass, field
from email.message import EmailMessage
from email.utils import parseaddr
from pathlib import Path

from dotenv import load_dotenv

logger = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class EmailConfigurationError(ValueError):
    """Indique une configuration e-mail absente ou invalide."""


class ReportAttachmentError(OSError):
    """Le PDF du rapport n'a pas pu être lu pour être joint au courriel."""


class EmailDeliveryError(RuntimeError):
    """L'envoi SMTP a échoué sans exposer le détail du serveur."""


@dataclass(frozen=True)
class EmailConfig:
    """Paramètres SMTP; le mot de passe est masqué dans sa représentation."""

    host: str
    port: int
    sender: str
    password: str = field(repr=False)
    recipient: str


def _validated_email_address(value: str, setting_name: str) -> str:
    """Valide sommairement une adresse sans afficher sa valeur."""

    if "\r" in value or "\n" in value:
        raise EmailConfigurationError(
            f"{setting_name} contient une adresse invalide."
        )

    address = parseaddr(value)[1]

    if (
        not address
        or address.count("@") != 1
        or not address.rsplit("@", 1)[1]
    ):
        raise EmailConfigurationError(
            f"{setting_name} contient une adresse invalide."
        )

    return address


def get_email_config() -> EmailConfig:
    """Charge et valide la configuration SMTP depuis l'environnement ou .env."""

    load_dotenv(PROJECT_ROOT / ".env")

    setting_names = (
        "SMTP_HOST",
        "SMTP_PORT",
        "SMTP_SENDER",
        "SMTP_PASSWORD",
        "SMTP_RECIPIENT",
    )

    values = {name: os.getenv(name) for name in setting_names}

    missing = [
        name
        for name, value in values.items()
        if (
            value is None
            or (name != "SMTP_PASSWORD" and not value.strip())
            or value == ""
        )
    ]

    if missing:
        raise EmailConfigurationError(
            "Configuration e-mail manquante : " + ", ".join(missing)
        )

    try:
        port = int(values["SMTP_PORT"].strip())
    except ValueError as exc:
        raise EmailConfigurationError(
            "SMTP_PORT doit être un nombre entier."
        ) from exc

    if not 1 <= port <= 65535:
        raise EmailConfigurationError(
            "SMTP_PORT doit être compris entre 1 et 65535."
        )

    host = values["SMTP_HOST"].strip()

    if any(character.isspace() for character in host):
        raise EmailConfigurationError(
            "SMTP_HOST contient une valeur invalide."
        )

    return EmailConfig(
        host=host,
        port=port,
        sender=_validated_email_address(
            values["SMTP_SENDER"].strip(),
            "SMTP_SENDER",
        ),
        password=values["SMTP_PASSWORD"],
        recipient=_validated_email_address(
            values["SMTP_RECIPIENT"].strip(),
            "SMTP_RECIPIENT",
        ),
    )


def build_report_email(
    config: EmailConfig,
    pdf_path: Path,
) -> EmailMessage:
    """Crée le message et joint un rapport PDF valide."""

    try:
        pdf_path = Path(pdf_path)

        if not pdf_path.is_file():
            raise ReportAttachmentError(
                "Le fichier PDF n'existe pas ou n'est pas un fichier valide."
            )

        with pdf_path.open("rb") as pdf_file:
            pdf_content = pdf_file.read()

        if not pdf_content:
            raise ReportAttachmentError(
                "Le fichier PDF est vide."
            )

    except ReportAttachmentError:
        raise
    except (OSError, TypeError, ValueError):
        raise ReportAttachmentError(
            "Impossible de lire le PDF à joindre."
        ) from None

    message = EmailMessage()
    message["Subject"] = "Bulletin de veille technologique"
    message["From"] = config.sender
    message["To"] = config.recipient

    message.set_content(
        "Bonjour,\n\n"
        "Veuillez trouver en pièce jointe le rapport de veille technologique.\n\n"
        "Bonne lecture,\n"
        "TechWatch AI"
    )

    message.add_attachment(
        pdf_content,
        maintype="application",
        subtype="pdf",
        filename=pdf_path.name,
    )

    return message


def send_report_email(pdf_path: Path) -> Path:
    """Envoie le rapport PDF fourni au destinataire configuré."""

    try:
        config = get_email_config()
    except EmailConfigurationError:
        logger.error("Configuration e-mail absente ou invalide.")
        raise

    try:
        pdf_path = Path(pdf_path)
        message = build_report_email(config, pdf_path)

    except ReportAttachmentError:
        logger.error("Impossible de lire le PDF du bulletin à joindre.")
        raise

    except (TypeError, ValueError):
        logger.error("Chemin du PDF du bulletin invalide.")
        raise ReportAttachmentError(
            "Le chemin du PDF à joindre est invalide."
        ) from None

    try:
        logger.info("Envoi du bulletin PDF par e-mail.")

        with smtplib.SMTP(
            config.host,
            config.port,
            timeout=30,
        ) as smtp_server:

            smtp_server.ehlo()

            smtp_server.starttls(
                context=ssl.create_default_context()
            )

            smtp_server.ehlo()

            smtp_server.login(
                config.sender,
                config.password,
            )

            smtp_server.send_message(message)

    except (OSError, smtplib.SMTPException):
        # Ne pas journaliser l'exception SMTP :
        # sa réponse peut contenir des informations sensibles.
        logger.error("Échec de l'envoi SMTP du bulletin PDF.")
        raise

    logger.info("Bulletin PDF envoyé.")

    return pdf_path
