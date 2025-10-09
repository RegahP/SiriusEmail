import asyncio
from app.services.email_service import EmailService
from app.providers.base import EmailProvider, OutgoingEmail

class DummyProvider(EmailProvider):
    name = "dummy"
    async def send(self, email: OutgoingEmail) -> None:
        print(f"[DummyProvider] would send to={email.to} subject={email.subject}")

async def main():
    svc = EmailService([DummyProvider()])
    await svc.send_email(OutgoingEmail(
        to="andrestombo2004@gmail.com",
        subject="Test",
        body="Hello world",
        from_email="no-reply@example.com"
    ))
    print("OK")

if __name__ == "__main__":
    asyncio.run(main())