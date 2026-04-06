from dataclasses import dataclass, field
from typing import List, Optional, Dict


@dataclass
class Attachment:
    filename: str
    data: bytes
    mimetype: str = "application/octet-stream"


@dataclass
class EmailMessage:
    """Represents an email to be sent."""

    to: List[str]
    subject: str
    body: str
    html: Optional[str] = None
    cc: List[str] = field(default_factory=list)
    bcc: List[str] = field(default_factory=list)
    reply_to: Optional[str] = None
    attachments: List[Attachment] = field(default_factory=list)
    headers: Dict[str, str] = field(default_factory=dict)

    def __post_init__(self):
        if isinstance(self.to, str):
            self.to = [self.to]
        if isinstance(self.cc, str):
            self.cc = [self.cc]
        if isinstance(self.bcc, str):
            self.bcc = [self.bcc]
        if not self.to:
            raise ValueError("At least one recipient is required")
        if not self.subject:
            raise ValueError("subject is required")
        if not self.body:
            raise ValueError("body is required")
