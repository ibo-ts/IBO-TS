"""Entry point for IBO-TS SEO/GEO/AEO Supervisor service."""

import os
import sys
import uvicorn
from pathlib import Path

# Add backend to path
BACKEND_DIR = Path(__file__).parent
sys.path.insert(0, str(BACKEND_DIR))
# Make the vendored sentinelseo crawl engine importable
SEO_CRAWLER_DIR = BACKEND_DIR / "core" / "seo_crawler"
if SEO_CRAWLER_DIR.exists() and str(SEO_CRAWLER_DIR) not in sys.path:
    sys.path.insert(0, str(SEO_CRAWLER_DIR))

# Load .env from backend directory
from dotenv import load_dotenv
ENV_PATH = BACKEND_DIR / ".env"
if ENV_PATH.exists():
    load_dotenv(dotenv_path=ENV_PATH, override=True)
else:
    load_dotenv()

# Export traces when an OTLP endpoint is configured (Railway sets it for traced
# services). Must run before the app is imported so FastAPI and the DB/HTTP
# clients get instrumented.
if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT") or os.getenv("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT"):
    # Railway's receiver accepts traces only.
    os.environ.setdefault("OTEL_METRICS_EXPORTER", "none")
    os.environ.setdefault("OTEL_LOGS_EXPORTER", "none")
    os.environ.setdefault("OTEL_EXPORTER_OTLP_PROTOCOL", "http/protobuf")

    from opentelemetry.instrumentation.auto_instrumentation import initialize

    initialize()


if __name__ == "__main__":
    port = int(os.getenv("SEO_SUPERVISOR_PORT", "8080"))
    host = os.getenv("SEO_SUPERVISOR_HOST", "0.0.0.0")
    env = os.getenv("APP_ENV", "development")

    print("=" * 60)
    print("IBO-TS SEO/GEO/AEO Supervisor")
    print(f"Environment: {env}")
    print(f"Host: {host}:{port}")
    print("=" * 60)

    uvicorn.run(
        "core.seo_supervisor.service:app",
        host=host,
        port=port,
        reload=False,
        log_level=os.getenv("LOG_LEVEL", "info").lower(),
    )
