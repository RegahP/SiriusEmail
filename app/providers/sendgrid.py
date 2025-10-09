from __future__ import annotations
import httpx
from app.providers.base import EmailProvider, OutgoingEmail, ProviderError
from app.settings import get_settings

settings = get_settings()

class SendGridProvider(EmailProvider):
    name = "sendgrid"

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or settings.SENDGRID_API_KEY
        if not self.api_key:
            pass

    async def send(self, email: OutgoingEmail) -> None:
        if not self.api_key:
            raise ProviderError("SendGrid not configured", retriable=False)

        url = "https://api.sendgrid.com/v3/mail/send"

        payload = {
            "personalizations": [{"to": [{"email": email.to}]}],
            "from": {"email": email.from_email or "no-reply@example.com"},
            "subject": email.subject,
            "content": [{"type": "text/plain", "value": email.body}],
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(url, json=payload, headers=headers)
        except httpx.RequestError as ex:
            raise ProviderError(f"SendGrid network error: {ex}", retriable=True) from ex

        if resp.status_code in (200, 202):
            return
        elif 500 <= resp.status_code < 600:
            raise ProviderError(f"SendGrid 5xx: {resp.status_code} {resp.text}", status_code=resp.status_code, retriable=True)
        else:
            raise ProviderError(f"SendGrid error: {resp.status_code} {resp.text}", status_code=resp.status_code, retriable=False)