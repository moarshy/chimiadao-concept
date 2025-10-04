"""Rate limiting middleware for FastAPI application."""

import time
from typing import Dict, Optional, Tuple
from collections import defaultdict, deque
import asyncio
import structlog

from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from app.config import settings

logger = structlog.get_logger()


class RateLimiter:
    """In-memory rate limiter using sliding window algorithm."""

    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests: Dict[str, deque] = defaultdict(deque)
        self.lock = asyncio.Lock()

    async def is_allowed(self, identifier: str) -> Tuple[bool, Dict[str, int]]:
        """Check if request is allowed and return rate limit info."""
        async with self.lock:
            now = time.time()
            user_requests = self.requests[identifier]

            # Remove expired requests (older than window)
            while user_requests and user_requests[0] <= now - self.window_seconds:
                user_requests.popleft()

            # Check if limit exceeded
            current_count = len(user_requests)
            allowed = current_count < self.max_requests

            if allowed:
                user_requests.append(now)

            # Calculate reset time (when oldest request will expire)
            reset_time = int(now + self.window_seconds)
            if user_requests:
                oldest_request = user_requests[0]
                reset_time = int(oldest_request + self.window_seconds)

            rate_limit_info = {
                "limit": self.max_requests,
                "remaining": max(0, self.max_requests - current_count - (1 if allowed else 0)),
                "reset": reset_time,
                "current_count": current_count
            }

            return allowed, rate_limit_info

    async def cleanup_expired(self):
        """Clean up expired entries to prevent memory leaks."""
        async with self.lock:
            now = time.time()
            expired_keys = []

            for identifier, user_requests in self.requests.items():
                # Remove expired requests
                while user_requests and user_requests[0] <= now - self.window_seconds:
                    user_requests.popleft()

                # Mark empty buckets for removal
                if not user_requests:
                    expired_keys.append(identifier)

            # Remove empty buckets
            for key in expired_keys:
                del self.requests[key]


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware with different limits for different endpoints."""

    def __init__(self, app):
        super().__init__(app)
        self.logger = logger.bind(middleware="rate_limit")

        # Initialize rate limiters for different endpoint categories
        self.limiters = {
            "default": RateLimiter(settings.rate_limit_requests_per_minute, 60),
            "auth": RateLimiter(20, 60),  # Stricter for auth endpoints
            "validation": RateLimiter(50, 60),  # Moderate for validation endpoints
            "admin": RateLimiter(200, 60),  # Higher for admin endpoints
        }

        # Endpoint patterns and their rate limit categories
        self.endpoint_patterns = {
            "/auth/": "auth",
            "/molecules/validate": "validation",
            "/reactions/validate": "validation",
            "/admin/": "admin",
        }

        # Start cleanup task
        asyncio.create_task(self._periodic_cleanup())

    def get_client_identifier(self, request: Request) -> str:
        """Get unique identifier for the client."""
        # Try to get user ID from request state (set by auth middleware)
        if hasattr(request.state, 'user_id'):
            return f"user:{request.state.user_id}"

        # Fall back to IP address
        client_ip = "unknown"
        if request.client:
            client_ip = request.client.host

        # Check for forwarded IP headers
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            client_ip = forwarded_for.split(",")[0].strip()

        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            client_ip = real_ip

        return f"ip:{client_ip}"

    def get_rate_limit_category(self, path: str) -> str:
        """Determine rate limit category based on request path."""
        for pattern, category in self.endpoint_patterns.items():
            if pattern in path:
                return category
        return "default"

    async def dispatch(self, request: Request, call_next) -> Response:
        """Apply rate limiting to requests."""
        start_time = time.time()

        try:
            # Get client identifier and rate limit category
            client_id = self.get_client_identifier(request)
            category = self.get_rate_limit_category(request.url.path)
            limiter = self.limiters[category]

            # Check rate limit
            allowed, rate_info = await limiter.is_allowed(client_id)

            if not allowed:
                # Log rate limit exceeded
                self.logger.warning(
                    "Rate limit exceeded",
                    client_id=client_id,
                    path=request.url.path,
                    method=request.method,
                    category=category,
                    current_count=rate_info["current_count"],
                    limit=rate_info["limit"],
                    correlation_id=getattr(request.state, 'correlation_id', None)
                )

                # Return rate limit error
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail={
                        "error": "Rate limit exceeded",
                        "limit": rate_info["limit"],
                        "window": limiter.window_seconds,
                        "reset_at": rate_info["reset"]
                    },
                    headers={
                        "X-RateLimit-Limit": str(rate_info["limit"]),
                        "X-RateLimit-Remaining": str(rate_info["remaining"]),
                        "X-RateLimit-Reset": str(rate_info["reset"]),
                        "Retry-After": str(rate_info["reset"] - int(time.time()))
                    }
                )

            # Process request
            response = await call_next(request)

            # Add rate limit headers to response
            response.headers["X-RateLimit-Limit"] = str(rate_info["limit"])
            response.headers["X-RateLimit-Remaining"] = str(rate_info["remaining"])
            response.headers["X-RateLimit-Reset"] = str(rate_info["reset"])

            # Log successful request with rate limit info
            duration_ms = int((time.time() - start_time) * 1000)
            self.logger.debug(
                "Request processed with rate limiting",
                client_id=client_id,
                path=request.url.path,
                method=request.method,
                category=category,
                status_code=response.status_code,
                duration_ms=duration_ms,
                remaining_requests=rate_info["remaining"],
                correlation_id=getattr(request.state, 'correlation_id', None)
            )

            return response

        except HTTPException:
            raise
        except Exception as e:
            self.logger.error(
                "Rate limiting middleware error",
                path=request.url.path,
                method=request.method,
                error=str(e),
                correlation_id=getattr(request.state, 'correlation_id', None),
                exc_info=True
            )
            # Continue without rate limiting if middleware fails
            return await call_next(request)

    async def _periodic_cleanup(self):
        """Periodically clean up expired rate limit entries."""
        while True:
            try:
                await asyncio.sleep(300)  # Clean up every 5 minutes
                for limiter in self.limiters.values():
                    await limiter.cleanup_expired()

                self.logger.debug("Rate limiter cleanup completed")

            except Exception as e:
                self.logger.error(
                    "Rate limiter cleanup failed",
                    error=str(e),
                    exc_info=True
                )


class SecurityMiddleware(BaseHTTPMiddleware):
    """Security middleware for additional protection."""

    def __init__(self, app):
        super().__init__(app)
        self.logger = logger.bind(middleware="security")

    async def dispatch(self, request: Request, call_next) -> Response:
        """Apply security headers and checks."""
        try:
            # Check for common attack patterns
            self._check_suspicious_patterns(request)

            # Process request
            response = await call_next(request)

            # Add security headers
            self._add_security_headers(response)

            return response

        except HTTPException:
            raise
        except Exception as e:
            self.logger.error(
                "Security middleware error",
                path=request.url.path,
                method=request.method,
                error=str(e),
                correlation_id=getattr(request.state, 'correlation_id', None),
                exc_info=True
            )
            # Continue without security checks if middleware fails
            return await call_next(request)

    def _check_suspicious_patterns(self, request: Request):
        """Check for suspicious request patterns."""
        # Check for overly long URLs
        if len(str(request.url)) > 2048:
            self.logger.warning(
                "Suspicious long URL detected",
                url_length=len(str(request.url)),
                path=request.url.path,
                correlation_id=getattr(request.state, 'correlation_id', None)
            )
            raise HTTPException(
                status_code=status.HTTP_414_REQUEST_URI_TOO_LONG,
                detail="Request URI too long"
            )

        # Check for SQL injection patterns in query parameters
        query_string = str(request.url.query).lower()
        sql_patterns = ['union', 'select', 'drop', 'delete', 'insert', '--', ';']
        if any(pattern in query_string for pattern in sql_patterns):
            self.logger.warning(
                "Suspicious SQL injection pattern detected",
                query_string=query_string,
                path=request.url.path,
                correlation_id=getattr(request.state, 'correlation_id', None)
            )

        # Check User-Agent header
        user_agent = request.headers.get("user-agent", "").lower()
        suspicious_agents = ['bot', 'crawler', 'spider', 'scan']
        if any(agent in user_agent for agent in suspicious_agents) and not user_agent.startswith('mozilla'):
            self.logger.info(
                "Bot or crawler detected",
                user_agent=user_agent,
                path=request.url.path,
                correlation_id=getattr(request.state, 'correlation_id', None)
            )

    def _add_security_headers(self, response: Response):
        """Add security headers to response."""
        # Prevent clickjacking
        response.headers["X-Frame-Options"] = "DENY"

        # Prevent MIME type sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"

        # Enable XSS protection
        response.headers["X-XSS-Protection"] = "1; mode=block"

        # Referrer policy
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # Content Security Policy (basic)
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "font-src 'self' https:; "
            "connect-src 'self' https:; "
            "frame-ancestors 'none';"
        )

        # HSTS for HTTPS (only add if using HTTPS)
        if settings.environment == "production":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"