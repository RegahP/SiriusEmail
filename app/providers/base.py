from __future__ import annotations
from dataclasses import dataclass

class ProviderError(Exception):
    def __init__(self, message: str, *, status_code: int | None = None, retriable: bool = True):
        super().__init__(message)
        self.status_code = status_code
        self.retriable = retriable

@dataclass(frozen=True)
class OutgoingEmail:
    to: str
    subject: str
    body: str
    from_email: str | None = None

class EmailProvider:
    name: str
    async def send(self, email: OutgoingEmail) -> None:  # pragma: no cover (interface)
        raise NotImplementedError