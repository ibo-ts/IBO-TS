"""
Rate Limiting Middleware — slowapi + Redis
===========================================
Production-grade rate limiting for API and Auth endpoints.
"""

import os
from functools import wraps
from typing import Optional

from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import redis.asyncio as redis


# Redis connection (optional). When REDIS_URL is unset we fall back to
# in-process memory storage so rate limiting still works without Redis.
REDIS_URL = os.getenv("REDIS_URL", "").strip()
STORAGE_URI = REDIS_URL or "memory://"

# Limiter instance
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["1000/hour", "100/minute"],  # Global defaults
    storage_uri=STORAGE_URI,
    strategy="fixed-window",
)

# Redis client for custom logic
redis_client: redis.Redis = None


async def init_rate_limiter():
    """Initialize Redis connection for rate limiter (optional)."""
    global redis_client
    if not REDIS_URL:
        return False
    try:
        redis_client = redis.from_url(
            REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
        )
        await redis_client.ping()
        return True
    except Exception as e:
        print(f"[RateLimiter] Redis connection failed: {e}")
        redis_client = None
        return False


async def close_rate_limiter():
    """Close Redis connection."""
    global redis_client
    if redis_client:
        await redis_client.close()


# Rate limit configurations
RATE_LIMITS = {
    # Auth endpoints - stricter limits
    "auth_login": "5/minute",           # Login attempts
    "auth_register": "3/minute",        # Registration
    "auth_otp_request": "3/minute",     # OTP requests
    "auth_otp_verify": "5/minute",      # OTP verification
    "auth_password_reset": "2/hour",    # Password reset requests
    
    # API endpoints
    "api_default": "100/minute",        # General API
    "api_signals": "30/minute",         # Signal queries
    "api_vault": "20/minute",           # Vault operations
    "api_trading": "10/minute",         # Trade execution
    
    # Public endpoints
    "public_market": "60/minute",       # Market data
    "public_pricing": "30/minute",      # Pricing pages
    
    # Strict limits for sensitive operations
    "strict": "10/minute",
    "very_strict": "5/minute",
}


def rate_limit(limit_or_key: str, limit_string: str = None, key_func=None):
    """
    Decorator for custom rate limits on specific endpoints using slowapi limiter.

    Supports two calling conventions:
        @rate_limit("10/minute")
        @rate_limit("auth_login", "5/minute")

    When a named key is supplied it is also looked up in RATE_LIMITS so the
    canonical definition stays in one place.
    """
    if limit_string is None:
        # Single-argument form: @rate_limit("10/minute")
        actual_limit = limit_or_key
    else:
        # Two-argument form: @rate_limit("auth_login", "5/minute")
        actual_limit = RATE_LIMITS.get(limit_string, limit_string)

    return limiter.limit(actual_limit, key_func=key_func)


async def check_rate_limit(key: str, limit: str, window_seconds: int = 60) -> tuple[bool, dict]:
    """
    Check rate limit manually for custom logic.
    Returns (allowed, info_dict).
    """
    if not redis_client:
        return True, {"allowed": True, "reason": "no_redis"}
    
    key = f"ratelimit:{key}"
    try:
        current = await redis_client.get(key)
        current = int(current) if current else 0
        
        # Parse limit (e.g., "10/minute" -> count=10, window=60)
        parts = limit.split("/")
        count = int(parts[0])
        period = parts[1] if len(parts) > 1 else "minute"
        
        window_map = {
            "second": 1,
            "minute": 60,
            "hour": 3600,
            "day": 86400,
        }
        window = window_map.get(period, 60)
        
        if current >= count:
            ttl = await redis_client.ttl(key)
            return False, {
                "allowed": False,
                "limit": count,
                "remaining": 0,
                "reset_in": max(ttl, 0),
                "retry_after": max(ttl, 0),
            }
        
        # Increment counter
        pipe = redis_client.pipeline()
        pipe.incr(key)
        if await redis_client.ttl(key) == -1:
            pipe.expire(key, window)
        await pipe.execute()
        
        return True, {
            "allowed": True,
            "limit": count,
            "remaining": count - current - 1,
            "reset_in": window,
        }
    except Exception as e:
        # Fail open - don't block on Redis errors
        return True, {"allowed": True, "reason": f"redis_error: {e}"}


def get_rate_limit_key(request: Request, prefix: str = "") -> str:
    """Generate rate limit key from request."""
    ip = get_remote_address(request)
    user_id = getattr(request.state, "user_id", None)
    if user_id:
        return f"{prefix}:user:{user_id}"
    return f"{prefix}:ip:{ip}"


async def rate_limit_middleware(request, call_next):
    """Middleware to add rate limit headers to responses."""
    response = await call_next(request)
    
    # Add rate limit headers if available
    if hasattr(request.state, "rate_limit"):
        rl = request.state.rate_limit
        response.headers["X-RateLimit-Limit"] = str(rl.get("limit", 0))
        response.headers["X-RateLimit-Remaining"] = str(rl.get("remaining", 0))
        response.headers["X-RateLimit-Reset"] = str(rl.get("reset_in", 0))
    
    return response


def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    """Custom handler for rate limit exceeded."""
    retry_after = getattr(exc, "retry_after", 60)
    detail = getattr(exc, "detail", str(exc))
    limit_str = str(getattr(exc, "limit", detail))
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={
            "error": "Rate limit exceeded",
            "message": "تعداد درخواست‌ها بیش از حد مجاز است. لطفاً کمی صبر کنید.",
            "detail": detail,
            "retry_after": retry_after,
        },
        headers={
            "Retry-After": str(retry_after),
            "X-RateLimit-Limit": limit_str,
            "X-RateLimit-Remaining": "0",
            "X-RateLimit-Reset": str(retry_after),
        },
    )


def setup_rate_limiter(app):
    """Setup rate limiter on FastAPI app."""
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
    app.middleware("http")(rate_limit_middleware)
    return app