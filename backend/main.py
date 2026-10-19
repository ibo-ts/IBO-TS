"""Server entrypoint for IBO-TS Multi-Exchange Backend Trading Gateway."""

import uvicorn
from core.config import settings

if __name__ == "__main__":
    print("=" * 65)
    print("  🚀 IBO-TS Backend Trading Gateway v2.1.0")
    print(f"  🌐 http://{settings.APP_HOST}:{settings.APP_PORT}")
    print(f"  📖 Swagger: http://localhost:{settings.APP_PORT}/docs")
    print("=" * 65)
    uvicorn.run("api.app:app", host=settings.APP_HOST, port=settings.APP_PORT, reload=False)
