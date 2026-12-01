from decimal import Decimal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    session_cookie_secure: bool = True
    admin_email: str | None = None
    admin_password: str | None = None
    session_days: int = 14
    # Card top-up stays disabled until both Stripe secrets are configured on the host.
    stripe_secret_key: str | None = None
    stripe_webhook_secret: str | None = None
    public_base_url: str = "https://rheincompute.de"
    # Transactional email; codes stay queued until SMTP is configured on the host.
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    mail_from: str | None = None
    # Invoice tax: a Kleinunternehmer (§19 UStG) charges no VAT and prints a note instead.
    invoice_vat_rate: Decimal = Decimal("19")
    small_business: bool = False
    # Where this control plane runs. Hosted AI API requests pass through it, so customers are told.
    control_plane_location: str = "Google Cloud europe-west3 (Frankfurt, Germany)"
    control_plane_country: str = "DE"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
