from dataclasses import dataclass, field
from typing import Optional


@dataclass
class EmailConfig:
    """SMTP configuration for sending emails."""

    host: str
    port: int
    username: str
    password: str
    sender_email: str
    sender_name: Optional[str] = None
    use_tls: bool = True
    use_ssl: bool = False
    timeout: int = 30

    def __post_init__(self):
        if self.use_tls and self.use_ssl:
            raise ValueError("use_tls and use_ssl cannot both be True")
        if not self.sender_email:
            raise ValueError("sender_email is required")
        if not self.host:
            raise ValueError("host is required")

    @property
    def sender(self) -> str:
        if self.sender_name:
            return f"{self.sender_name} <{self.sender_email}>"
        return self.sender_email
