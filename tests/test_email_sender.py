import smtplib
from email.message import EmailMessage
from unittest.mock import MagicMock

import pytest

from backend.reports import email_sender


def _config():
    return email_sender.EmailConfig(
        host="smtp.invalid",
        port=2525,
        sender="sender@example.invalid",
        password="not-a-real-password",
        recipient="recipient@example.invalid",
    )


def _set_valid_environment(monkeypatch):
    monkeypatch.setattr(email_sender, "load_dotenv", lambda *_args, **_kwargs: None)
    monkeypatch.setenv("SMTP_HOST", "smtp.invalid")
    monkeypatch.setenv("SMTP_PORT", "2525")
    monkeypatch.setenv("SMTP_SENDER", "sender@example.invalid")
    monkeypatch.setenv("SMTP_PASSWORD", "not-a-real-password")
    monkeypatch.setenv("SMTP_RECIPIENT", "recipient@example.invalid")


def test_get_email_config_rejects_missing_settings(monkeypatch):
    monkeypatch.setattr(email_sender, "load_dotenv", lambda *_args, **_kwargs: None)
    for name in (
        "SMTP_HOST",
        "SMTP_PORT",
        "SMTP_SENDER",
        "SMTP_PASSWORD",
        "SMTP_RECIPIENT",
    ):
        monkeypatch.delenv(name, raising=False)

    with pytest.raises(email_sender.EmailConfigurationError):
        email_sender.get_email_config()


def test_get_email_config_rejects_invalid_port(monkeypatch):
    _set_valid_environment(monkeypatch)
    monkeypatch.setenv("SMTP_PORT", "not-a-port")

    with pytest.raises(email_sender.EmailConfigurationError):
        email_sender.get_email_config()


def test_build_report_email_attaches_pdf(tmp_path):
    pdf_path = tmp_path / "simulated-report.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 simulated")

    message = email_sender.build_report_email(_config(), pdf_path)

    assert isinstance(message, EmailMessage)
    assert message["Subject"] == "Bulletin de veille technologique"
    assert message["From"] == "sender@example.invalid"
    assert message["To"] == "recipient@example.invalid"
    attachments = list(message.iter_attachments())
    assert len(attachments) == 1
    assert attachments[0].get_content_type() == "application/pdf"
    assert attachments[0].get_filename() == pdf_path.name
    assert attachments[0].get_payload(decode=True) == pdf_path.read_bytes()


def test_send_report_email_uses_mock_smtp(monkeypatch, tmp_path):
    pdf_path = tmp_path / "simulated-report.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 simulated")
    smtp_context = MagicMock()
    smtp_context.__exit__.return_value = False
    smtp_client = smtp_context.__enter__.return_value
    smtp_factory = MagicMock(return_value=smtp_context)
    monkeypatch.setattr(email_sender, "get_email_config", _config)
    monkeypatch.setattr(email_sender, "generate_pdf_report", lambda: pdf_path)
    monkeypatch.setattr(email_sender.smtplib, "SMTP", smtp_factory)

    result = email_sender.send_report_email()

    assert result == pdf_path
    smtp_factory.assert_called_once_with("smtp.invalid", 2525, timeout=30)
    smtp_client.starttls.assert_called_once()
    smtp_client.login.assert_called_once_with(
        "sender@example.invalid", "not-a-real-password"
    )
    sent_message = smtp_client.send_message.call_args.args[0]
    assert sent_message["To"] == "recipient@example.invalid"
    assert len(list(sent_message.iter_attachments())) == 1


def test_send_report_email_reraises_smtp_errors_without_logging_details(
    monkeypatch, tmp_path, caplog
):
    pdf_path = tmp_path / "simulated-report.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 simulated")
    smtp_context = MagicMock()
    smtp_context.__exit__.return_value = False
    smtp_client = smtp_context.__enter__.return_value
    smtp_client.send_message.side_effect = smtplib.SMTPException(
        "simulated-private-server-response"
    )
    monkeypatch.setattr(email_sender, "get_email_config", _config)
    monkeypatch.setattr(email_sender, "generate_pdf_report", lambda: pdf_path)
    monkeypatch.setattr(
        email_sender.smtplib,
        "SMTP",
        MagicMock(return_value=smtp_context),
    )

    with pytest.raises(smtplib.SMTPException):
        email_sender.send_report_email()

    assert "simulated-private-server-response" not in caplog.text
