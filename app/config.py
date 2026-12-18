import warnings
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url


class Settings(BaseSettings):
    database_url: str
    app_secret: str = "dev-only-change-me"
    admin_username: str = "admin"
    admin_password: str = "changeme"
    session_max_age_seconds: int = 60 * 60 * 24 * 7
    session_cookie_secure: bool = False
    security_require_strong_credentials: bool = False
    security_api_docs: bool = False
    security_csrf_enabled: bool = True
    security_csp_enforce: bool = True
    security_csp_report_only: bool = True
    reconcile_on_assign: bool = True
    billing_check_interval_minutes: int = 15
    notification_due_soon_days: int = 3
    storage_root: str = "/share-manager"
    backup_dir: str = "/share-manager/backups"
    attachment_dir: str = "/share-manager/attachments"
    backup_schedule_hour: int = 3
    backup_check_interval_minutes: int = 5
    backup_retention_daily: int = 7
    backup_retention_weekly: int = 4
    backup_retention_monthly: int = 6
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @model_validator(mode="after")
    def check_production_credentials(self):
        problems = []
        secret = self.app_secret.strip()
        if len(secret) < 32 or secret in {"dev-only-change-me", "replace-with-another-long-random-string"}:
            problems.append("APP_SECRET must be a persistent random value of at least 32 characters")
        if len(self.admin_password) < 12 or self.admin_password.lower() in {"changeme", "replace-this-before-first-start", "password1234"}:
            problems.append("ADMIN_PASSWORD must be a strong password of at least 12 characters")
        if problems:
            message = "; ".join(problems)
            if self.security_require_strong_credentials:
                raise ValueError(message)
            warnings.warn(message + "; enable SECURITY_REQUIRE_STRONG_CREDENTIALS in production", RuntimeWarning)
        return self

    @field_validator("database_url")
    @classmethod
    def require_postgresql(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("DATABASE_URL is required; Share Manager requires PostgreSQL")
        try:
            backend = make_url(value).get_backend_name()
        except Exception as exc:
            raise ValueError(f"DATABASE_URL is invalid: {exc}") from exc
        if backend != "postgresql":
            raise ValueError(
                f"Unsupported database backend '{backend}'. Share Manager requires PostgreSQL."
            )
        return value


settings = Settings()
