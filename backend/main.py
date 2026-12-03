"""Server entrypoint for IBO-TS Multi-Exchange Backend Trading Gateway."""

import os
import uvicorn
from fastapi import Request
from fastapi.responses import JSONResponse

from api.app import app
from core.config import resolve_listen_port, settings


async def get_assetlinks():
    """Serve Digital Asset Links JSON for Android TWA and Cafe Bazaar verification."""
    raw_sha = os.getenv("ANDROID_CERT_SHA256", "").strip()
    fingerprints = [fp.strip() for fp in raw_sha.split(",") if fp.strip()]

    android_target: dict = {
        "namespace": "android_app",
        "package_name": "com.ibots.trading",
    }
    if fingerprints:
        android_target["sha256_cert_fingerprints"] = fingerprints

    payload = [
        {
            "relation": ["delegate_permission/common.handle_all_urls"],
            "target": android_target,
        },
        {
            "relation": ["check_validation"],
            "target": {
                "namespace": "cafebazaar_twa",
                "package_name": "com.ibots.trading",
            },
        },
    ]
    return JSONResponse(
        content=payload,
        media_type="application/json",
        headers={"Cache-Control": "public, max-age=3600"},
    )


# Register before api.app's /{full_path:path} SPA catch-all so it is not shadowed.
app.add_api_route(
    "/.well-known/assetlinks.json",
    get_assetlinks,
    methods=["GET"],
    include_in_schema=False,
)
_assetlinks_route = app.router.routes.pop()
app.router.routes.insert(0, _assetlinks_route)


@app.middleware("http")
async def ensure_sensitive_api_no_store(request: Request, call_next):
    """Ensure auth and exchange API responses are never cached by WebViews."""
    response = await call_next(request)
    path = request.url.path
    if path.startswith("/api/v1/auth/") or path.startswith("/api/v1/exchanges/"):
        existing = response.headers.get("Cache-Control", "")
        if "no-store" not in existing.lower():
            response.headers["Cache-Control"] = "no-store"
    return response





if __name__ == "__main__":
    port = resolve_listen_port()
    print("=" * 65)
    print("  🚀 IBO-TS Backend Trading Gateway v2.3.2")
    print(f"  🌐 http://{settings.APP_HOST}:{port}")
    print(f"  📖 Swagger: http://localhost:{port}/docs")
    print("=" * 65)
    uvicorn.run(app, host=settings.APP_HOST, port=port, reload=False)
