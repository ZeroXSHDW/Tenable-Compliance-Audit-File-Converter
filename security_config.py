#!/usr/bin/env python3
"""Security configuration module for the Tenable Compliance Audit File Converter HTTP server.

This module provides configurable security settings including:
- CORS origin management
- Rate limiting configuration
- Authentication token configuration

Usage:
    from security_config import SecurityConfig, load_security_config

    config = load_security_config()
    if config.auth_token:
        # Requires authentication
        pass
"""

from __future__ import annotations

import os
import time
from collections import defaultdict
from dataclasses import dataclass, field


@dataclass
class RateLimitConfig:
    """Configuration for rate limiting.

    Attributes:
        max_requests: Maximum number of requests allowed in the time window.
        window_seconds: Time window in seconds for rate limiting.
    """

    max_requests: int = 100
    window_seconds: int = 60


@dataclass
class SecurityConfig:
    """Security configuration for the HTTP server.

    Attributes:
        allowed_origins: List of allowed CORS origins. Use ["*"] for no restriction.
        auth_token: Optional authentication token. If None or empty, no auth required.
        rate_limit: Rate limiting configuration.
    """

    allowed_origins: list[str] = field(default_factory=lambda: ["http://localhost:8080"])
    auth_token: str | None = None
    rate_limit: RateLimitConfig = field(default_factory=RateLimitConfig)


class RateLimiter:
    """In-memory rate limiter using sliding window algorithm.

    Tracks requests per client IP and enforces rate limits.

    Example:
        limiter = RateLimiter(max_requests=100, window_seconds=60)
        if limiter.check("127.0.0.1"):
            # Allow request
            pass
        else:
            # Rate limit exceeded
            pass
    """

    def __init__(self, max_requests: int = 100, window_seconds: int = 60) -> None:
        """Initialize the rate limiter.

        Args:
            max_requests: Maximum requests allowed per IP in the window.
            window_seconds: Time window in seconds.
        """
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict[str, list[float]] = defaultdict(list)

    def check(self, client_ip: str) -> bool:
        """Check if a request from the given IP should be allowed.

        Args:
            client_ip: Client IP address.

        Returns:
            True if request should be allowed, False if rate limited.
        """
        now = time.time()
        # Clean old requests outside the window
        self._requests[client_ip] = [
            timestamp for timestamp in self._requests[client_ip]
            if now - timestamp < self.window_seconds
        ]

        if len(self._requests[client_ip]) >= self.max_requests:
            return False

        self._requests[client_ip].append(now)
        return True

    def get_remaining(self, client_ip: str) -> int:
        """Get remaining requests for an IP.

        Args:
            client_ip: Client IP address.

        Returns:
            Number of requests remaining in the current window.
        """
        now = time.time()
        recent_requests = [
            timestamp for timestamp in self._requests[client_ip]
            if now - timestamp < self.window_seconds
        ]
        return max(0, self.max_requests - len(recent_requests))

    def get_reset_time(self, client_ip: str) -> float:
        """Get time until rate limit resets for an IP.

        Args:
            client_ip: Client IP address.

        Returns:
            Seconds until the rate limit window resets (0 if not limited).
        """
        if not self._requests[client_ip]:
            return 0.0
        oldest_request = min(self._requests[client_ip])
        reset_time = oldest_request + self.window_seconds - time.time()
        return max(0.0, reset_time)


def load_security_config() -> SecurityConfig:
    """Load security configuration from environment variables.

    Environment Variables:
        CORS_ORIGIN: Comma-separated list of allowed CORS origins.
                     Use "*" for no restriction. Default: "http://localhost:8080"
        AUTH_TOKEN: Optional authentication token. If empty, no auth required.
        RATE_LIMIT_MAX: Maximum requests per window. Default: 100
        RATE_LIMIT_WINDOW: Rate limit window in seconds. Default: 60

    Returns:
        SecurityConfig instance with loaded settings.
    """
    # Parse CORS origins
    cors_origin = os.environ.get("CORS_ORIGIN", "http://localhost:8080")
    if cors_origin == "*":
        allowed_origins = ["*"]
    else:
        allowed_origins = [origin.strip() for origin in cors_origin.split(",") if origin.strip()]

    # Parse auth token (None means no auth required)
    auth_token = os.environ.get("AUTH_TOKEN")
    if not auth_token:
        auth_token = None

    # Parse rate limit settings
    rate_limit_max = int(os.environ.get("RATE_LIMIT_MAX", "100"))
    rate_limit_window = int(os.environ.get("RATE_LIMIT_WINDOW", "60"))

    rate_limit = RateLimitConfig(
        max_requests=rate_limit_max,
        window_seconds=rate_limit_window
    )

    return SecurityConfig(
        allowed_origins=allowed_origins,
        auth_token=auth_token,
        rate_limit=rate_limit
    )


# Module-level singleton for convenience
_config: SecurityConfig | None = None
_rate_limiter: RateLimiter | None = None


def get_config() -> SecurityConfig:
    """Get the global security configuration singleton.

    Returns:
        SecurityConfig instance.
    """
    global _config
    if _config is None:
        _config = load_security_config()
    return _config


def get_rate_limiter() -> RateLimiter:
    """Get the global rate limiter singleton.

    Returns:
        RateLimiter instance configured with SecurityConfig settings.
    """
    global _rate_limiter
    if _rate_limiter is None:
        config = get_config()
        _rate_limiter = RateLimiter(
            max_requests=config.rate_limit.max_requests,
            window_seconds=config.rate_limit.window_seconds
        )
    return _rate_limiter


def reset_config() -> None:
    """Reset the global configuration (useful for testing)."""
    global _config, _rate_limiter
    _config = None
    _rate_limiter = None


if __name__ == "__main__":
    # Print current configuration for debugging
    config = load_security_config()
    print("Security Configuration:")
    print(f"  Allowed Origins: {config.allowed_origins}")
    print(f"  Auth Token Required: {'Yes' if config.auth_token else 'No'}")
    print(f"  Rate Limit: {config.rate_limit.max_requests} requests per {config.rate_limit.window_seconds}s")
