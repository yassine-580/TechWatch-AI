import smtplib
import ssl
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


@pytest.mark.parametrize("port", ["0", "65536"])
def test_get_email_config_rejects_port_out_of_range(monkeypatch, port):
    _set_valid_environment(monkeypatch)
    monkeypatch.setenv("SMTP_PORT", port)

    with pytest.raises(email_sender.EmailConfigurationError):
        email_sender.get_email_config()


@pytest.mark.parametrize(
    ("setting", "value"),
    [
        ("SMTP_SENDER", "not-an-email"),
        ("SMTP_RECIPIENT", "not-an-email"),
        ("SMTP_SENDER", "sender@example.invalid\r\nBcc: other@example.invalid"),
    ],
)
def test_get_email_config_rejects_invalid_email_addresses(
    monkeypatch, setting, value
):
    _set_valid_environment(monkeypatch)
    monkeypatch.setenv(setting, value)

    with pytest.raises(email_sender.EmailConfigurationError):
        email_sender.get_email_config()


def test_get_email_config_loads_project_env_outside_project_directory(
    monkeypatch, tmp_path
):
    project_root = tmp_path / "project"
    project_root.mkdir()
    (project_root / ".env").write_text(
        "SMTP_HOST=smtp-file.invalid\n"
        "SMTP_PORT=587\n"
        "SMTP_SENDER=sender@example.invalid\n"
        "SMTP_PASSWORD=test-file-password\n"
        "SMTP_RECIPIENT=recipient@example.invalid\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(email_sender, "PROJECT_ROOT", project_root)
    monkeypatch.chdir(tmp_path)
    for name in (
        "SMTP_HOST",
        "SMTP_PORT",
        "SMTP_SENDER",
        "SMTP_PASSWORD",
        "SMTP_RECIPIENT",
    ):
        monkeypatch.delenv(name, raising=False)

    config = email_sender.get_email_config()

    assert config.host == "smtp-file.invalid"
    assert config.port == 587
    assert config.sender == "sender@example.invalid"
    assert config.recipient == "recipient@example.invalid"
    assert config.password == "test-file-password"


def test_system_environment_takes_priority_over_project_env(
    monkeypatch, tmp_path
):
    project_root = tmp_path / "project"
    project_root.mkdir()
    (project_root / ".env").write_text(
        "SMTP_HOST=smtp-file.invalid\n"
        "SMTP_PORT=587\n"
        "SMTP_SENDER=sender@example.invalid\n"
        "SMTP_PASSWORD=test-file-password\n"
        "SMTP_RECIPIENT=recipient@example.invalid\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(email_sender, "PROJECT_ROOT", project_root)
    for name in (
        "SMTP_PORT",
        "SMTP_SENDER",
        "SMTP_PASSWORD",
        "SMTP_RECIPIENT",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("SMTP_HOST", "smtp-system.invalid")

    config = email_sender.get_email_config()

    assert config.host == "smtp-system.invalid"
    assert config.password == "test-file-password"
    assert "test-file-password" not in repr(config)


def test_build_report_email_attaches_pdf(tmp_path):
    pdf_path = tmp_path / "simulated-report.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 simulated")

    message = email_sender.build_report_email(_config(), pdf_path)

    assert isinstance(message, EmailMessage)
    assert message["Subject"] == "Bulletin de veille technologique"
    assert message["From"] == "sender@example.invalid"
    assert message["To"] == "recipient@example.invalid"
    text_body = message.get_body(preferencelist=("plain",))
    assert text_body.get_content_type() == "text/plain"
    assert not any(part.get_content_type() == "text/html" for part in message.walk())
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
    tls_context = smtp_client.starttls.call_args.kwargs["context"]
    assert isinstance(tls_context, ssl.SSLContext)
    assert tls_context.verify_mode == ssl.CERT_REQUIRED
    assert tls_context.check_hostname
    assert smtp_client.ehlo.call_count == 2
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


def test_send_report_email_does_not_log_authentication_details(
    monkeypatch, tmp_path, caplog
):
    pdf_path = tmp_path / "simulated-report.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 simulated")
    smtp_context = MagicMock()
    smtp_context.__exit__.return_value = False
    smtp_client = smtp_context.__enter__.return_value
    smtp_client.login.side_effect = smtplib.SMTPAuthenticationError(
        535, b"simulated-private-authentication-response"
    )
    monkeypatch.setattr(email_sender, "get_email_config", _config)
    monkeypatch.setattr(email_sender, "generate_pdf_report", lambda: pdf_path)
    monkeypatch.setattr(
        email_sender.smtplib,
        "SMTP",
        MagicMock(return_value=smtp_context),
    )

    with pytest.raises(smtplib.SMTPAuthenticationError):
        email_sender.send_report_email()

    assert "not-a-real-password" not in caplog.text
    assert "simulated-private-authentication-response" not in caplog.text


def test_send_report_email_handles_connection_errors_without_logging_details(
    monkeypatch, tmp_path, caplog
):
    pdf_path = tmp_path / "simulated-report.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 simulated")
    smtp_factory = MagicMock(
        side_effect=OSError("simulated-private-connection-detail")
    )
    monkeypatch.setattr(email_sender, "get_email_config", _config)
    monkeypatch.setattr(email_sender, "generate_pdf_report", lambda: pdf_path)
    monkeypatch.setattr(email_sender.smtplib, "SMTP", smtp_factory)

    with pytest.raises(OSError):
        email_sender.send_report_email()

    assert "not-a-real-password" not in caplog.text
    assert "simulated-private-connection-detail" not in caplog.text
