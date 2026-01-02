"""
API Security Middleware for Sonus AI.

Provides:
- APIKeyMiddleware: Validates X-API-Key header for protected endpoints
- RateLimitMiddleware: In-memory rate limiting per client IP
- RequestTimingMiddleware: Request timing and logging
"""

import logging
import os
import time
import uuid
from collections import defaultdict
from typing import Callable, Dict, List, Tuple

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

log = logging.getLogger(__name__)


# =============================================================================
# API Key Authentication Middleware
# =============================================================================


class APIKeyMiddleware(BaseHTTPMiddleware):
    """
    Validates X-API-Key header for protected endpoints.

    Skips validation for:
    - /voice/* webhooks (SignalWire has its own authentication)
    - /health, /health/live, /health/ready (monitoring endpoints)
    - /media/* WebSocket streams (SignalWire controlled)
    """

    # Paths that don't require API key authentication
    # Note: /dialer/* has its own authentication via require_auth decorator
    EXEMPT_PATH_PREFIXES: Tuple[str, ...] = (
        "/voice/",
        "/media/",
        "/health",
        "/docs",
        "/openapi.json",
        "/redoc",
        "/dialer/",
        "/recordings/",
        "/avr/",
        "/api/",
        "/metrics",
    )

    EXEMPT_EXACT_PATHS: Tuple[str, ...] = (
        "/",
        "/health",
        "/health/live",
        "/health/ready",
    )

    def __init__(self, app, api_key: str = None):
        super().__init__(app)
        self.api_key = api_key or os.environ.get("API_SECRET_KEY", "")
        if not self.api_key:
            log.warning(
                "API_SECRET_KEY not configured - API key validation disabled. "
                "Set API_SECRET_KEY environment variable for production."
            )

    def _is_exempt(self, path: str) -> bool:
        """Check if path is exempt from API key validation."""
        # Check exact matches first
        if path in self.EXEMPT_EXACT_PATHS:
            return True

        # Check prefix matches
        for prefix in self.EXEMPT_PATH_PREFIXES:
            if path.startswith(prefix):
                return True

        return False

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request and validate API key if required."""
        path = request.url.path

        # Skip validation for exempt paths
        if self._is_exempt(path):
            return await call_next(request)

        # Skip validation if no API key configured (development mode)
        if not self.api_key:
            return await call_next(request)

        # Get API key from header
        provided_key = request.headers.get("X-API-Key", "")

        if not provided_key:
            log.warning(
                f"Missing API key for {request.method} {path} from {request.client.host}"
            )
            return JSONResponse(
                status_code=401,
                content={
                    "error": "unauthorized",
                    "message": "Missing X-API-Key header",
                },
            )

        # Validate API key (constant-time comparison to prevent timing attacks)
        if not self._secure_compare(provided_key, self.api_key):
            log.warning(
                f"Invalid API key for {request.method} {path} from {request.client.host}"
            )
            return JSONResponse(
                status_code=403,
                content={
                    "error": "forbidden",
                    "message": "Invalid API key",
                },
            )

        return await call_next(request)

    @staticmethod
    def _secure_compare(a: str, b: str) -> bool:
        """Constant-time string comparison to prevent timing attacks."""
        import hmac

        return hmac.compare_digest(a.encode(), b.encode())


# =============================================================================
# Rate Limiting Middleware
# =============================================================================


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Simple in-memory rate limiter using sliding window.

    Default: 120 requests/minute per client IP.

    Skips rate limiting for:
    - /voice/* webhooks (SignalWire controls call rate)
    - /media/* WebSocket streams (SignalWire controlled)
    """

    # Paths exempt from rate limiting
    EXEMPT_PATH_PREFIXES: Tuple[str, ...] = (
        "/voice/",
        "/media/",
    )

    def __init__(
        self,
        app,
        requests_per_minute: int = 120,
        cleanup_interval: int = 60,
    ):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.window_seconds = 60
        self.cleanup_interval = cleanup_interval

        # Store: {client_ip: [(timestamp, ...], ...}
        self._requests: Dict[str, List[float]] = defaultdict(list)
        self._last_cleanup = time.time()

    def _is_exempt(self, path: str) -> bool:
        """Check if path is exempt from rate limiting."""
        for prefix in self.EXEMPT_PATH_PREFIXES:
            if path.startswith(prefix):
                return True
        return False

    def _cleanup_old_entries(self) -> None:
        """Remove expired entries to prevent memory growth."""
        now = time.time()

        # Only cleanup periodically
        if now - self._last_cleanup < self.cleanup_interval:
            return

        self._last_cleanup = now
        cutoff = now - self.window_seconds

        # Remove old timestamps and empty entries
        empty_keys = []
        for client_ip, timestamps in self._requests.items():
            # Filter to only recent timestamps
            self._requests[client_ip] = [ts for ts in timestamps if ts > cutoff]
            if not self._requests[client_ip]:
                empty_keys.append(client_ip)

        # Remove empty entries
        for key in empty_keys:
            del self._requests[key]

    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP, respecting X-Forwarded-For header."""
        # Check for forwarded header (behind reverse proxy)
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            # Take the first IP in the chain (original client)
            return forwarded.split(",")[0].strip()

        # Fall back to direct client
        return request.client.host if request.client else "unknown"

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request and apply rate limiting."""
        path = request.url.path

        # Skip rate limiting for exempt paths
        if self._is_exempt(path):
            return await call_next(request)

        # Periodic cleanup
        self._cleanup_old_entries()

        client_ip = self._get_client_ip(request)
        now = time.time()
        cutoff = now - self.window_seconds

        # Get recent requests for this client
        timestamps = self._requests[client_ip]

        # Filter to window and count
        recent = [ts for ts in timestamps if ts > cutoff]
        self._requests[client_ip] = recent

        if len(recent) >= self.requests_per_minute:
            # Calculate retry-after (when oldest request expires)
            oldest = min(recent) if recent else now
            retry_after = int(oldest + self.window_seconds - now) + 1
            retry_after = max(1, retry_after)

            log.warning(
                f"Rate limit exceeded for {client_ip}: "
                f"{len(recent)}/{self.requests_per_minute} requests in {self.window_seconds}s"
            )

            return JSONResponse(
                status_code=429,
                content={
                    "error": "too_many_requests",
                    "message": f"Rate limit exceeded. Maximum {self.requests_per_minute} requests per minute.",
                    "retry_after": retry_after,
                },
                headers={"Retry-After": str(retry_after)},
            )

        # Record this request
        self._requests[client_ip].append(now)

        # Add rate limit headers to response
        response = await call_next(request)

        remaining = self.requests_per_minute - len(self._requests[client_ip])
        response.headers["X-RateLimit-Limit"] = str(self.requests_per_minute)
        response.headers["X-RateLimit-Remaining"] = str(max(0, remaining))
        response.headers["X-RateLimit-Reset"] = str(int(now + self.window_seconds))

        return response


# =============================================================================
# Request Timing Middleware
# =============================================================================


class RequestTimingMiddleware(BaseHTTPMiddleware):
    """
    Logs request timing and adds request ID header.

    - Adds X-Request-ID header to all requests
    - Logs slow requests (>100ms) as WARNING
    - Logs webhook SLA breaches (>200ms) as ERROR for /voice/* endpoints
    """

    # Timing thresholds in milliseconds
    SLOW_REQUEST_MS = 100
    WEBHOOK_SLA_MS = 200

    # Webhook path prefixes
    WEBHOOK_PREFIXES: Tuple[str, ...] = ("/voice/",)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request with timing."""
        # Generate or extract request ID
        request_id = request.headers.get("X-Request-ID")
        if not request_id:
            request_id = str(uuid.uuid4())

        # Store in request state for access in handlers
        request.state.request_id = request_id

        path = request.url.path
        method = request.method

        # Time the request
        start_time = time.perf_counter()

        try:
            response = await call_next(request)
        except Exception as e:
            # Log error with request ID
            elapsed_ms = (time.perf_counter() - start_time) * 1000
            log.error(
                f"[{request_id}] {method} {path} failed after {elapsed_ms:.1f}ms: {e}"
            )
            raise

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        # Add timing headers
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time"] = f"{elapsed_ms:.1f}ms"

        # Check if this is a webhook endpoint
        is_webhook = any(path.startswith(prefix) for prefix in self.WEBHOOK_PREFIXES)

        # Log based on timing thresholds
        if is_webhook and elapsed_ms > self.WEBHOOK_SLA_MS:
            log.error(
                f"[{request_id}] WEBHOOK SLA BREACH: {method} {path} "
                f"took {elapsed_ms:.1f}ms (limit: {self.WEBHOOK_SLA_MS}ms) "
                f"status={response.status_code}"
            )
        elif elapsed_ms > self.SLOW_REQUEST_MS:
            log.warning(
                f"[{request_id}] SLOW REQUEST: {method} {path} "
                f"took {elapsed_ms:.1f}ms (threshold: {self.SLOW_REQUEST_MS}ms) "
                f"status={response.status_code}"
            )
        else:
            # Debug level for normal requests
            log.debug(
                f"[{request_id}] {method} {path} "
                f"completed in {elapsed_ms:.1f}ms status={response.status_code}"
            )

        return response
