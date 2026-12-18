"""Configuration module for loading and managing environment variables."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file from BACKEND directory (not project root)
BASE_DIR = Path(__file__).resolve().parent.parent  # backend/
ENV_PATH = BASE_DIR / ".env"                      # backend/.env
if ENV_PATH.exists():
    load_dotenv(dotenv_path=ENV_PATH, override=True)
else:
    load_dotenv()


class Settings:
    APP_ENV: str = os.getenv("APP_ENV", "development")
    APP_HOST: str = os.getenv("APP_HOST", "0.0.0.0")
    APP_PORT: int = int(os.getenv("APP_PORT", "8000"))
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    GATEWAY_SECRET_KEY: str = os.getenv("GATEWAY_SECRET_KEY", "")
    DEFAULT_TIMEOUT: float = float(os.getenv("DEFAULT_TIMEOUT", "15.0"))
    ENABLE_SIMULATION_MODE: bool = os.getenv("ENABLE_SIMULATION_MODE", "false").lower() in ("true", "1", "yes")

    # Telegram
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHANNEL_ID: str = os.getenv("TELEGRAM_CHANNEL_ID", "")
    TELEGRAM_ENABLED: bool = os.getenv("TELEGRAM_ENABLED", "false").lower() in ("true", "1", "yes")
    TELEGRAM_AUTOMATION_ENABLED: bool = os.getenv("TELEGRAM_AUTOMATION_ENABLED", "false").lower() in ("true", "1", "yes")

    # Google Analytics / Search Console
    GA4_PROPERTY_ID_COM: str = os.getenv("GA4_PROPERTY_ID_COM", "")
    GA4_PROPERTY_ID_IR: str = os.getenv("GA4_PROPERTY_ID_IR", "")
    GSC_CREDENTIALS_FILE: str = os.getenv("GSC_CREDENTIALS_FILE", "")
    GA4_CREDENTIALS_FILE: str = os.getenv("GA4_CREDENTIALS_FILE", "")
    GSC_SITE_URL: str = os.getenv("GSC_SITE_URL", "")

    # Cloudflare
    CLOUDFLARE_API_TOKEN: str = os.getenv("CLOUDFLARE_API_TOKEN", "")
    CLOUDFLARE_ACCOUNT_ID: str = os.getenv("CLOUDFLARE_ACCOUNT_ID", "")
    CLOUDFLARE_ZONE_ID_COM: str = os.getenv("CLOUDFLARE_ZONE_ID_COM", "")
    CLOUDFLARE_ZONE_ID_IR: str = os.getenv("CLOUDFLARE_ZONE_ID_IR", "")


settings = Settings()


def resolve_listen_port() -> int:
    """Return the backend listen port.

    The unified container runs nginx on PORT (public) and the backend on
    APP_PORT (internal, proxied by nginx). APP_PORT wins when set; PORT is
    the fallback for standalone deployments.
    """
    return int(os.getenv("APP_PORT") or os.getenv("PORT") or str(settings.APP_PORT))
