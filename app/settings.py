from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    # Pydantic v2 reads .env automatically when configured here
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Auth / JWT
    JWT_SECRET_KEY: str = Field("supersecretkey123", env="JWT_SECRET_KEY")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Email / quota
    EMAIL_QUOTA_PER_DAY: int = 1000

    # Provider selection (used in Task 2+)
    PROVIDER_PRIMARY: str | None = None   # e.g. "mailgun" or "sendgrid"
    PROVIDER_SECONDARY: str | None = None

    # Mailgun (Task 2+)
    MAILGUN_API_KEY: str | None = None
    MAILGUN_DOMAIN: str | None = None
    MAILGUN_BASE_URL: str = "https://api.mailgun.net/v3"

    # SendGrid (Task 2+)
    SENDGRID_API_KEY: str | None = None

@lru_cache
def get_settings() -> Settings:
    return Settings()