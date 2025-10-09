from __future__ import annotations
import time
from typing import Sequence
from app.providers import EmailProvider, OutgoingEmail, ProviderError
from app.settings import get_settings
from fastapi import Depends

settings = get_settings()

class EmailService:
    """
    Sends email using ordered providers with simple failover.
    A tiny 'circuit breaker' prevents hammering a failing provider for a short window.
    """

    def __init__(self, providers: Sequence[EmailProvider], open_window_seconds: int = 30):
        if not providers:
            raise ValueError("At least one email provider must be configured")
        self.providers = list(providers)
        self._open_until: dict[str, float] = {}  # provider_name -> unix_ts
        self._open_window_seconds = open_window_seconds

    def _is_open(self, name: str) -> bool:
        return self._open_until.get(name, 0) > time.time()

    def _trip(self, name: str) -> None:
        self._open_until[name] = time.time() + self._open_window_seconds

    async def send_email(self, email: OutgoingEmail) -> None:
        last_error: ProviderError | None = None

        for provider in self.providers:
            if self._is_open(provider.name):
                continue  # skip temporarily-open (failing) provider

            try:
                await provider.send(email)
                # Success → reset breaker for this provider
                self._open_until.pop(provider.name, None)
                return
            except ProviderError as ex:
                last_error = ex
                if ex.retriable:
                    # Temporarily open breaker and try next provider
                    self._trip(provider.name)
                    continue
                # Non-retriable → stop immediately
                raise

        # If we exhausted providers:
        if last_error:
            raise last_error
        raise ProviderError("No provider available", retriable=True)

# === Dependency wiring for FastAPI (will be used in Task 3) ===
from app.providers import MailgunProvider, SendGridProvider

def get_email_service() -> EmailService:
    """
    Builds the service based on settings.PROVIDER_PRIMARY/SECONDARY.
    If a provider isn't configured (missing keys), it will fail with non-retriable error when used.
    """

    if settings.DEV_USE_DUMMY_PROVIDER:
        from app.providers.base import EmailProvider, OutgoingEmail
        class _Dummy(EmailProvider):
            name = "dummy"
            async def send(self, email: OutgoingEmail) -> None:
                print(f"[Dummy] would send to={email.to} subject={email.subject}")
        return EmailService([_Dummy()])
    
    primary = (settings.PROVIDER_PRIMARY or "").lower().strip()
    secondary = (settings.PROVIDER_SECONDARY or "").lower().strip()

    def build(name: str) -> EmailProvider | None:
        if name == "mailgun":
            return MailgunProvider()
        if name == "sendgrid":
            return SendGridProvider()
        return None

    providers: list[EmailProvider] = []
    if primary:
        p = build(primary)
        if p:
            providers.append(p)
    if secondary:
        s = build(secondary)
        if s:
            providers.append(s)

    # If none specified, you can still choose a default ordering here (optional)
    if not providers:
        # Example default: try SendGrid then Mailgun, but only if keys exist
        # Leaving empty raises a clear error at startup below.
        pass

    if not providers:
        # Fail fast so misconfiguration is obvious
        # (You can relax this to allow routes to start; but clearer to fail early.)
        # Raise ValueError rather than ProviderError so startup shows a config issue.
        raise ValueError(
            "Email providers not configured. Set PROVIDER_PRIMARY/PROVIDER_SECONDARY in .env "
            "and the corresponding API keys."
        )

    return EmailService(providers)