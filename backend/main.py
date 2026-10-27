"""Server entrypoint for IBO-TS Multi-Exchange Backend Trading Gateway."""

import uvicorn
from core.config import resolve_listen_port, settings

if __name__ == "__main__":
    port = resolve_listen_port()
    print("=" * 65)
    print("  🚀 IBO-TS Backend Trading Gateway v2.3.4")
    print(f"  🌐 http://{settings.APP_HOST}:{port}")
    print(f"  📖 Swagger: http://localhost:{port}/docs")
    print("=" * 65)
    uvicorn.run("api.app:app", host=settings.APP_HOST, port=port, reload=False)
