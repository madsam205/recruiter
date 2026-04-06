class EmailNotifierError(Exception):
    """Base exception for email_notifier."""


class ConfigurationError(EmailNotifierError):
    """Raised when configuration is invalid."""


class SendError(EmailNotifierError):
    """Raised when sending an email fails."""
