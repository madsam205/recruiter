from .notifier import EmailNotifier
from .config import EmailConfig
from .exceptions import EmailNotifierError, ConfigurationError, SendError

__all__ = ["EmailNotifier", "EmailConfig", "EmailNotifierError", "ConfigurationError", "SendError"]
__version__ = "0.1.0"
