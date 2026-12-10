"""Envoi sécurisé des rapports PDF par e-mail."""

import logging
import os
import smtplib
import ssl
from dataclasses import dataclass, field
from email.message import EmailMessage
from email.utils import parseaddr
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

from backend.reports.pdf_generator import generate_pdf_report


logger = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class EmailConfigurationError(ValueError):
    """Indique une configuration e-mail absente ou invalide."""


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
        raise EmailConfigurationError(f"{setting_name} contient une adresse invalide.")

    address = parseaddr(value)[1]
    if not address or address.count("@") != 1 or not address.rsplit("@", 1)[1]:
        raise EmailConfigurationError(f"{setting_name} contient une adresse invalide.")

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
        raise EmailConfigurationError("SMTP_PORT doit être un nombre entier.") from exc

    if not 1 <= port <= 65535:
        raise EmailConfigurationError("SMTP_PORT doit être compris entre 1 et 65535.")

    host = values["SMTP_HOST"].strip()
    if any(character.isspace() for character in host):
        raise EmailConfigurationError("SMTP_HOST contient une valeur invalide.")

    return EmailConfig(
        host=host,
        port=port,
        sender=_validated_email_address(values["SMTP_SENDER"].strip(), "SMTP_SENDER"),
        password=values["SMTP_PASSWORD"],
        recipient=_validated_email_address(
            values["SMTP_RECIPIENT"].strip(), "SMTP_RECIPIENT"
        ),
    )


def build_report_email(config: EmailConfig, pdf_path: Path) -> EmailMessage:
    """Crée le message et joint le rapport PDF fourni."""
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

    with pdf_path.open("rb") as pdf_file:
        message.add_attachment(
            pdf_file.read(),
            maintype="application",
            subtype="pdf",
            filename=pdf_path.name,
        )

    return message


def send_report_email() -> Path:
    """Génère le rapport, puis l'envoie au destinataire configuré."""
    try:
        config = get_email_config()
    except EmailConfigurationError:
        logger.error("Configuration e-mail absente ou invalide.")
        raise

    report_path: Optional[Path] = None
    try:
        report_path = generate_pdf_report()
        message = build_report_email(config, report_path)

        logger.info("Envoi du bulletin PDF par e-mail.")
        with smtplib.SMTP(config.host, config.port, timeout=30) as smtp_server:
            smtp_server.ehlo()
            smtp_server.starttls(context=ssl.create_default_context())
            smtp_server.ehlo()
            smtp_server.login(config.sender, config.password)
            smtp_server.send_message(message)
    except (OSError, smtplib.SMTPException):
        # Ne pas journaliser l'exception SMTP: sa réponse peut contenir des
        # informations sensibles fournies par le serveur.
        logger.error("Échec de l'envoi SMTP du bulletin PDF.")
        raise

    logger.info("Bulletin PDF envoyé.")
    return report_path
