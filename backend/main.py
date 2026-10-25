"""Server entrypoint for IBO-TS Multi-Exchange Backend Trading Gateway."""

import os
import uvicorn
from core.config import settings

if __name__ == "__main__":
    # Render sets PORT env var; fallback to APP_PORT for local dev
    port = int(os.getenv("PORT", str(settings.APP_PORT)))
    print("=" * 65)
    print("  🚀 IBO-TS Backend Trading Gateway v2.1.0")
    print(f"  🌐 http://{settings.APP_HOST}:{port}")
    print(f"  📖 Swagger: http://localhost:{port}/docs")
    print("=" * 65)
    uvicorn.run("api.app:app", host=settings.APP_HOST, port=port, reload=False)
