import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from typing import List, Optional, Union

from .config import EmailConfig
from .message import EmailMessage, Attachment
from .exceptions import ConfigurationError, SendError


class EmailNotifier:
    """Send email notifications via SMTP."""

    def __init__(self, config: EmailConfig):
        self.config = config

    def send(self, message: EmailMessage) -> None:
        """Send a single email message."""
        mime = self._build_mime(message)
        recipients = message.to + message.cc + message.bcc
        self._send_mime(mime, recipients)

    def send_simple(
        self,
        to: Union[str, List[str]],
        subject: str,
        body: str,
        html: Optional[str] = None,
    ) -> None:
        """Convenience method to send a plain email without building EmailMessage."""
        message = EmailMessage(to=to, subject=subject, body=body, html=html)
        self.send(message)

    def _build_mime(self, message: EmailMessage) -> MIMEMultipart:
        mime = MIMEMultipart("alternative") if not message.attachments else MIMEMultipart("mixed")
        mime["From"] = self.config.sender
        mime["To"] = ", ".join(message.to)
        mime["Subject"] = message.subject

        if message.cc:
            mime["Cc"] = ", ".join(message.cc)
        if message.reply_to:
            mime["Reply-To"] = message.reply_to
        for key, value in message.headers.items():
            mime[key] = value

        # Attach text parts
        if message.attachments:
            alt = MIMEMultipart("alternative")
            alt.attach(MIMEText(message.body, "plain", "utf-8"))
            if message.html:
                alt.attach(MIMEText(message.html, "html", "utf-8"))
            mime.attach(alt)
        else:
            mime.attach(MIMEText(message.body, "plain", "utf-8"))
            if message.html:
                mime.attach(MIMEText(message.html, "html", "utf-8"))

        for attachment in message.attachments:
            self._attach_file(mime, attachment)

        return mime

    def _attach_file(self, mime: MIMEMultipart, attachment: Attachment) -> None:
        part = MIMEBase(*attachment.mimetype.split("/", 1))
        part.set_payload(attachment.data)
        encoders.encode_base64(part)
        part.add_header("Content-Disposition", "attachment", filename=attachment.filename)
        mime.attach(part)

    def _send_mime(self, mime: MIMEMultipart, recipients: List[str]) -> None:
        cfg = self.config
        try:
            if cfg.use_ssl:
                context = ssl.create_default_context()
                with smtplib.SMTP_SSL(cfg.host, cfg.port, context=context, timeout=cfg.timeout) as server:
                    server.login(cfg.username, cfg.password)
                    server.sendmail(cfg.sender_email, recipients, mime.as_string())
            else:
                with smtplib.SMTP(cfg.host, cfg.port, timeout=cfg.timeout) as server:
                    if cfg.use_tls:
                        server.starttls(context=ssl.create_default_context())
                    if cfg.username and cfg.password:
                        server.login(cfg.username, cfg.password)
                    server.sendmail(cfg.sender_email, recipients, mime.as_string())
        except smtplib.SMTPAuthenticationError as e:
            raise SendError(f"Authentication failed: {e}") from e
        except smtplib.SMTPRecipientsRefused as e:
            raise SendError(f"Recipients refused: {e}") from e
        except smtplib.SMTPException as e:
            raise SendError(f"SMTP error: {e}") from e
        except OSError as e:
            raise SendError(f"Connection error: {e}") from e
