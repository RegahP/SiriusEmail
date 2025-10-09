from __future__ import annotations
import httpx
from app.providers.base import EmailProvider, OutgoingEmail, ProviderError
from app.settings import get_settings

settings = get_settings()

class MailgunProvider(EmailProvider):
    name = "mailgun"

    def __init__(self, api_key: str | None = None, domain: str | None = None, base_url: str | None = None):
        self.api_key = api_key or settings.MAILGUN_API_KEY
        self.domain = domain or settings.MAILGUN_DOMAIN
        self.base_url = (base_url or settings.MAILGUN_BASE_URL).rstrip("/")

        if not (self.api_key and self.domain):
            pass

    async def send(self, email: OutgoingEmail) -> None:
        if not (self.api_key and self.domain):
            raise ProviderError("Mailgun not configured", retriable=False)

        url = f"{self.base_url}/{self.domain}/messages"
        data = {
            "from": email.from_email or f"no-reply@{self.domain}",
            "to": [email.to],
            "subject": email.subject,
            "text": email.body,
        }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(url, data=data, auth=("api", self.api_key))
        except httpx.RequestError as ex:
            raise ProviderError(f"Mailgun network error: {ex}", retriable=True) from ex

        if 200 <= resp.status_code < 300:
            return
        elif 500 <= resp.status_code < 600:
            raise ProviderError(f"Mailgun 5xx: {resp.status_code} {resp.text}", status_code=resp.status_code, retriable=True)
        else:
            raise ProviderError(f"Mailgun error: {resp.status_code} {resp.text}", status_code=resp.status_code, retriable=False)