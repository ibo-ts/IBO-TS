"""
Structured Logging Middleware — structlog + JSON + Correlation IDs
==================================================================
Production-grade structured logging with correlation IDs, JSON output,
and integration with Loki/ELK/Grafana.
"""

import os
import sys
import time
import uuid
import logging
from contextvars import ContextVar
from typing import Optional, Dict, Any
from urllib.parse import parse_qsl, urlencode

import structlog
from structlog.stdlib import LoggerFactory
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

# Context variable for correlation ID
correlation_id_var: ContextVar[str] = ContextVar('correlation_id', default='')


def get_correlation_id() -> str:
    """Get current correlation ID or generate new one."""
    cid = correlation_id_var.get()
    if not cid:
        cid = str(uuid.uuid4())[:8]
        correlation_id_var.set(cid)
    return cid


def set_correlation_id(cid: str) -> None:
    """Set correlation ID for current context."""
    correlation_id_var.set(cid)


def clear_correlation_id() -> None:
    """Clear correlation ID."""
    correlation_id_var.set('')


def configure_logging() -> None:
    """Configure structlog with JSON output for production."""
    is_production = os.getenv("APP_ENV", "").lower() == "production"
    
    # Shared processors
    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
        structlog.dev.set_exc_info,
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        add_correlation_id,
    ]

    if is_production:
        # JSON output for production (Loki/ELK compatible)
        processors = shared_processors + [
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer()
        ]
    else:
        # Human-readable for development
        processors = shared_processors + [
            structlog.dev.ConsoleRenderer(colors=True)
        ]

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Configure stdlib logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=logging.INFO,
    )


def add_correlation_id(logger, method_name, event_dict):
    """Add correlation ID to log entries."""
    cid = get_correlation_id()
    if cid:
        event_dict["correlation_id"] = cid
    return event_dict


def get_logger(name: Optional[str] = None) -> structlog.BoundLogger:
    """Get structured logger instance."""
    return structlog.get_logger(name)


_SENSITIVE_QUERY_KEYS = (
    "token", "key", "secret", "password", "passwd", "auth", "code", "signature",
)


def _safe_query(query: str) -> str:
    """Redact credential-like query parameters before logging."""
    try:
        pairs = parse_qsl(query, keep_blank_values=True)
    except Exception:
        return ""
    return urlencode([
        (k, "***" if any(s in k.lower() for s in _SENSITIVE_QUERY_KEYS) else v)
        for k, v in pairs
    ])


class LoggingMiddleware:
    """Middleware to add correlation IDs and log requests/responses."""
    
    def __init__(self, app):
        self.app = app
        self.logger = get_logger("http")
    
    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # Generate correlation ID
        headers = dict(scope.get("headers") or [])
        correlation_id = (headers.get(b"x-correlation-id") or b"").decode() or str(uuid.uuid4())[:8]
        set_correlation_id(correlation_id)
        
        # Add to scope for downstream use
        scope["correlation_id"] = correlation_id
        
        # Log request
        request_logger = structlog.get_logger("http.request")
        request_logger.info(
            "request_started",
            method=scope.get("method"),
            path=scope.get("path"),
            query_string=_safe_query(scope.get("query_string", b"").decode()),
            client=scope.get("client"),
        )
        
        start_time = time.time()
        status_code = 500
        response_size = 0
        
        async def send_wrapper(message):
            nonlocal status_code, response_size
            if message["type"] == "http.response.start":
                status_code = message.get("status", 500)
            elif message["type"] == "http.response.body":
                body = message.get("body", b"")
                response_size += len(body)
            await send(message)
        
        try:
            await self.app(scope, receive, send)
        except Exception as e:
            get_logger("http.error").exception(
                "request_failed",
                path=scope.get("path"),
                error=str(e),
                exc_info=True
            )
            raise
        finally:
            duration = time.time() - start_time
            
            # Log response
            log_level = "info"
            if status_code >= 500:
                log_level = "error"
            elif status_code >= 400:
                log_level = "warning"
            
            getattr(structlog.get_logger("http.response"), log_level)(
                "request_completed",
                method=scope.get("method"),
                path=scope.get("path"),
                status_code=status_code,
                duration_ms=round((time.time() - start_time) * 1000, 2),
                response_size=response_size,
            )


def setup_logging(app):
    """Setup structured logging for FastAPI app."""
    configure_logging()
    
    # Add middleware
    from starlette.middleware.base import BaseHTTPMiddleware
    from starlette.middleware.base import RequestResponseEndpoint
    from starlette.requests import Request
    from starlette.responses import Response
    from starlette.types import ASGIApp
    
    class StructuredLoggingMiddleware(BaseHTTPMiddleware):
        def __init__(self, app: ASGIApp):
            super().__init__(app)
            self.logger = structlog.get_logger("http")
        
        async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
            # Generate or extract correlation ID
            correlation_id = request.headers.get("x-correlation-id") or str(uuid.uuid4())[:8]
            set_correlation_id(correlation_id)
            
            # Add to request state
            request.state.correlation_id = correlation_id
            
            # Log request
            logger = structlog.get_logger("http.request")
            logger.info(
                "request_started",
                method=request.method,
                path=request.url.path,
                query_params=_safe_query(request.url.query),
                client=request.client.host if request.client else None,
                user_agent=request.headers.get("user-agent"),
            )
            
            start_time = time.time()
            status_code = 500
            
            try:
                response = await call_next(request)
                status_code = response.status_code
                response.headers["X-Correlation-ID"] = correlation_id
                return response
            except Exception as e:
                structlog.get_logger("http.error").exception(
                    "request_failed",
                    path=request.url.path,
                    error=str(e),
                )
                raise
            finally:
                duration = time.time() - start_time
                log_level = "info"
                if status_code >= 500:
                    log_level = "error"
                elif status_code >= 400:
                    log_level = "warning"
                
                logger = structlog.get_logger("http.response")
                getattr(logger, log_level)(
                    "request_completed",
                    method=request.method,
                    path=request.url.path,
                    status_code=status_code,
                    duration_ms=round((time.time() - start_time) * 1000, 2),
                )
    
    app.add_middleware(StructuredLoggingMiddleware)
    return app


# Context manager for adding context to logs
class LogContext:
    """Context manager for adding temporary context to logs."""
    
    def __init__(self, **kwargs):
        self.context = kwargs
    
    def __enter__(self):
        structlog.contextvars.bind_contextvars(**self.context)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        structlog.contextvars.unbind_contextvars(*self.context.keys())


# Convenience functions for common log patterns
def log_db_query(query: str, params: dict = None, duration_ms: float = None):
    """Log database query."""
    logger = structlog.get_logger("db")
    logger.debug(
        "db_query",
        query=query[:500],
        params=params,
        duration_ms=duration_ms,
    )


def log_external_api_call(service: str, endpoint: str, method: str, status_code: int, duration_ms: float):
    """Log external API call."""
    logger = structlog.get_logger("external_api")
    logger.info(
        "external_api_call",
        service=service,
        endpoint=endpoint,
        method=method,
        status_code=status_code,
        duration_ms=duration_ms,
    )


def log_business_event(event_type: str, user_id: str = None, **kwargs):
    """Log business event."""
    logger = structlog.get_logger("business")
    logger.info(
        "business_event",
        event_type=event_type,
        user_id=user_id,
        **kwargs,
    )


def log_security_event(event_type: str, user_id: str = None, ip: str = None, details: dict = None, severity: str = "warning"):
    """Log security event."""
    logger = structlog.get_logger("security")
    log_func = getattr(logger, severity.lower(), logger.warning)
    log_func(
        "security_event",
        event_type=event_type,
        user_id=user_id,
        ip=ip,
        details=details or {},
    )


def log_cache_operation(operation: str, key: str, hit: bool = None, duration_ms: float = None):
    """Log cache operation."""
    logger = structlog.get_logger("cache")
    logger.debug(
        "cache_operation",
        operation=operation,
        key=key[:100] if key else None,
        hit=hit,
        duration_ms=duration_ms,
    )


# Initialize logging on import
configure_logging()