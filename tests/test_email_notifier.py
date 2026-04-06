import pytest
from unittest.mock import patch, MagicMock
from email_notifier import EmailNotifier, EmailConfig
from email_notifier.message import EmailMessage, Attachment
from email_notifier.exceptions import SendError


@pytest.fixture
def config():
    return EmailConfig(
        host="smtp.example.com",
        port=587,
        username="user@example.com",
        password="secret",
        sender_email="user@example.com",
        sender_name="Test Sender",
    )


@pytest.fixture
def notifier(config):
    return EmailNotifier(config)


class TestEmailConfig:
    def test_sender_with_name(self, config):
        assert config.sender == "Test Sender <user@example.com>"

    def test_sender_without_name(self):
        cfg = EmailConfig(
            host="smtp.example.com", port=587,
            username="u", password="p",
            sender_email="u@example.com",
        )
        assert cfg.sender == "u@example.com"

    def test_tls_and_ssl_raises(self):
        with pytest.raises(ValueError, match="use_tls and use_ssl cannot both be True"):
            EmailConfig(
                host="h", port=465, username="u", password="p",
                sender_email="u@example.com", use_tls=True, use_ssl=True,
            )

    def test_missing_sender_email_raises(self):
        with pytest.raises(ValueError):
            EmailConfig(host="h", port=587, username="u", password="p", sender_email="")


class TestEmailMessage:
    def test_string_to_converted_to_list(self):
        msg = EmailMessage(to="a@b.com", subject="Hi", body="Hello")
        assert msg.to == ["a@b.com"]

    def test_empty_to_raises(self):
        with pytest.raises(ValueError):
            EmailMessage(to=[], subject="Hi", body="Hello")

    def test_empty_subject_raises(self):
        with pytest.raises(ValueError):
            EmailMessage(to="a@b.com", subject="", body="Hello")


class TestEmailNotifier:
    @patch("smtplib.SMTP")
    def test_send_simple_uses_starttls(self, mock_smtp_cls, notifier):
        mock_server = MagicMock()
        mock_smtp_cls.return_value.__enter__.return_value = mock_server

        notifier.send_simple("to@example.com", "Subject", "Body")

        mock_smtp_cls.assert_called_once_with("smtp.example.com", 587, timeout=30)
        mock_server.starttls.assert_called_once()
        mock_server.login.assert_called_once_with("user@example.com", "secret")
        mock_server.sendmail.assert_called_once()

    @patch("smtplib.SMTP_SSL")
    def test_send_with_ssl(self, mock_smtp_ssl_cls):
        cfg = EmailConfig(
            host="smtp.example.com", port=465,
            username="u", password="p",
            sender_email="u@example.com",
            use_tls=False, use_ssl=True,
        )
        notifier = EmailNotifier(cfg)
        mock_server = MagicMock()
        mock_smtp_ssl_cls.return_value.__enter__.return_value = mock_server

        notifier.send_simple("to@example.com", "Subject", "Body")

        mock_smtp_ssl_cls.assert_called_once()
        mock_server.sendmail.assert_called_once()

    @patch("smtplib.SMTP")
    def test_send_with_html(self, mock_smtp_cls, notifier):
        mock_server = MagicMock()
        mock_smtp_cls.return_value.__enter__.return_value = mock_server

        notifier.send_simple("to@example.com", "Subject", "Plain text", html="<b>HTML</b>")

        import base64
        _, _, raw = mock_server.sendmail.call_args[0]
        # MIME parts are base64-encoded; decode before asserting
        assert base64.b64encode(b"Plain text").decode() in raw
        assert base64.b64encode(b"<b>HTML</b>").decode() in raw

    @patch("smtplib.SMTP")
    def test_send_with_attachment(self, mock_smtp_cls, notifier):
        mock_server = MagicMock()
        mock_smtp_cls.return_value.__enter__.return_value = mock_server

        msg = EmailMessage(
            to="to@example.com",
            subject="Subject",
            body="Body",
            attachments=[Attachment(filename="file.txt", data=b"hello", mimetype="text/plain")],
        )
        notifier.send(msg)

        _, _, raw = mock_server.sendmail.call_args[0]
        assert "file.txt" in raw

    @patch("smtplib.SMTP")
    def test_send_with_cc_and_bcc(self, mock_smtp_cls, notifier):
        mock_server = MagicMock()
        mock_smtp_cls.return_value.__enter__.return_value = mock_server

        msg = EmailMessage(
            to="to@example.com",
            subject="Subject",
            body="Body",
            cc=["cc@example.com"],
            bcc=["bcc@example.com"],
        )
        notifier.send(msg)

        _, recipients, _ = mock_server.sendmail.call_args[0]
        assert "cc@example.com" in recipients
        assert "bcc@example.com" in recipients

    @patch("smtplib.SMTP")
    def test_smtp_error_raises_send_error(self, mock_smtp_cls, notifier):
        import smtplib
        mock_smtp_cls.side_effect = smtplib.SMTPException("boom")

        with pytest.raises(SendError, match="SMTP error"):
            notifier.send_simple("to@example.com", "Subject", "Body")
