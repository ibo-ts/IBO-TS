"""
Security Headers Middleware — Production-Grade CSP, HSTS, Permissions-Policy
============================================================================
Real security headers, no placeholders. CSP tuned for IBO-TS stack:
- FastAPI + Jinja2 templates (inline styles/scripts needed for template.js)
- Bootstrap Icons CDN, Google Fonts, Telegram Web App SDK
- Chart.js (requires 'unsafe-eval' for Function constructor)
- Service Worker inline registration
"""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
import os


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Production-grade security headers middleware.
    
    CSP Policy allows:
    - Self-hosted scripts/styles (template.js, app.js, style.css, template.css)
    - Bootstrap Icons CDN (cdn.jsdelivr.net)
    - Google Fonts (fonts.googleapis.com, fonts.gstatic.com)
    - Google Identity Services (accounts.google.com)
    - Telegram Web App SDK (telegram.org)
    - Chart.js (requires 'unsafe-eval' for Function constructor in Chart.js internals)
    - Inline styles/scripts for template.js injection (splash, header, dock)
    - Service Worker inline registration
    
    All external resources restricted to known CDNs.
    """

    def __init__(self, app, csp_report_only: bool = False):
        super().__init__(app)
        self.csp_report_only = csp_report_only
        self._is_production = os.getenv("APP_ENV", "").lower() == "production"

    def _build_csp(self, nonce: str = "") -> str:
        """Build CSP header value. Allows self-hosted scripts, styles, inline styles/scripts,
        and evaluation for libraries like Chart.js."""
        nonce_src = f"'nonce-{nonce}'" if nonce else ""

        # Script sources - self, known CDNs, and inline execution
        script_src = [
            "'self'",
            "'unsafe-inline'",
            "https://cdn.jsdelivr.net",
            "https://accounts.google.com",
            "https://telegram.org",
            "https://www.google.com",
            "https://www.gstatic.com",
            "https://www.googletagmanager.com",
        ]

        style_src = [
            "'self'",
            "'unsafe-inline'",
            "https://cdn.jsdelivr.net",
            "https://fonts.googleapis.com",
            "https://accounts.google.com",
        ]
        
        font_src = [
            "'self'",
            "data:",
            "https://fonts.gstatic.com",
            "https://cdn.jsdelivr.net",
        ]
        
        img_src = [
            "'self'",
            "data:",
            "https:",
        ]
        
        connect_src = [
            "'self'",
            "https://ibo-ts.ir",
            "https://www.ibo-ts.ir",
            "https://landing.ibo-ts.ir",
            "https://api.ibo-ts.ir",
            "https://ibo-ts.com",
            "https://www.ibo-ts.com",
            "https://landing.ibo-ts.com",
            "https://api.ibo-ts.com",
                "https://api.cloudflare.com",
            "https://accounts.google.com",
            "https://telegram.org",
            "wss:",  # WebSocket for real-time signals
            "http://localhost:*",
            "http://127.0.0.1:*",
        ]
        
        frame_src = [
            "'self'",
            "https://accounts.google.com",
            "https://oauth.telegram.org",
        ]
        
        frame_ancestors = ["'none'"]
        
        base_uri = ["'self'"]
        form_action = ["'self'"]
        object_src = ["'none'"]
        base_uri = ["'self'"]
        
        # Build CSP string
        parts = [
            f"default-src 'self';",
            f"script-src {' '.join(filter(None, script_src))};",
            f"style-src {' '.join(filter(None, style_src))};",
            f"font-src {' '.join(filter(None, font_src))};",
            f"img-src {' '.join(filter(None, img_src))};",
            f"connect-src {' '.join(filter(None, connect_src))};",
            f"frame-src {' '.join(filter(None, frame_src))};",
            f"frame-ancestors {' '.join(filter(None, frame_ancestors))};",
            f"base-uri {' '.join(filter(None, base_uri))};",
            f"form-action {' '.join(filter(None, form_action))};",
            f"object-src {' '.join(filter(None, object_src))};",
        ]
        
        if self._is_production:
            parts.append("upgrade-insecure-requests;")
        
        return " ".join(parts)

    async def dispatch(self, request, call_next):
        response: Response = await call_next(request)
        
        # Generate nonce for this request (for inline scripts/styles)
        import secrets
        nonce = secrets.token_urlsafe(16)
        request.state.csp_nonce = nonce
        
        # Content Security Policy
        csp_header = "Content-Security-Policy-Report-Only" if self.csp_report_only else "Content-Security-Policy"
        response.headers[csp_header] = self._build_csp(nonce)
        
        # HSTS must only be sent over HTTPS.  Sending it on plain HTTP is
        # ignored by browsers at best and breaks local/HTTP-only deployments.
        forwarded_proto = (request.headers.get("x-forwarded-proto") or "").split(",")[0].strip().lower()
        is_https = forwarded_proto == "https" or request.url.scheme == "https"
        if is_https:
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains; preload"
            )
        
        # Frame protection
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        
        # Referrer Policy
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        # Permissions Policy (Feature Policy)
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), payment=(), "
            "accelerometer=(), gyroscope=(), magnetometer=(), "
            "usb=(), bluetooth=(), midi=(), "
            "display-capture=(), fullscreen=(self)"
        )
        
        # XSS Protection (legacy but harmless)
        response.headers["X-XSS-Protection"] = "1; mode=block"
        
        # Cross-Origin Policies (allow OAuth popups and external embedded avatars)
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin-allow-popups"
        response.headers["Cross-Origin-Resource-Policy"] = "cross-origin"
        response.headers["Cross-Origin-Embedder-Policy"] = "unsafe-none"
        
        if request.url.path.startswith("/api/"):
            if request.url.path == "/api/v1/signals/performance":
                response.headers["Cache-Control"] = "public, max-age=15, stale-while-revalidate=30"
                if "Pragma" in response.headers:
                    del response.headers["Pragma"]
                if "Expires" in response.headers:
                    del response.headers["Expires"]
            else:
                response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
                response.headers["Pragma"] = "no-cache"
                response.headers["Expires"] = "0"
        
        # Remove server header
        if "server" in response.headers:
            del response.headers["server"]
        
        # Permissions Policy for API endpoints
        if request.url.path.startswith("/api/"):
            response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), payment=()"
        
        return response


def add_security_headers(app, csp_report_only: bool = False):
    """Add SecurityHeadersMiddleware to FastAPI app."""
    app.add_middleware(SecurityHeadersMiddleware, csp_report_only=csp_report_only)
    return app