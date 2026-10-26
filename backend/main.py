"""Server entrypoint for IBO-TS Multi-Exchange Backend Trading Gateway."""

import os
import uvicorn
from core.config import settings

if __name__ == "__main__":
    # The unified container runs nginx on PORT (public) and the backend on
    # APP_PORT (internal, proxied by nginx). Prefer APP_PORT when set; fall
    # back to PORT for standalone deployments.
    port = int(os.getenv("APP_PORT") or os.getenv("PORT") or str(settings.APP_PORT))
    print("=" * 65)
    print("  🚀 IBO-TS Backend Trading Gateway v2.3.2")
    print(f"  🌐 http://{settings.APP_HOST}:{port}")
    print(f"  📖 Swagger: http://localhost:{port}/docs")
    print("=" * 65)
    uvicorn.run("api.app:app", host=settings.APP_HOST, port=port, reload=False)
