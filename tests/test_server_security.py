#!/usr/bin/env python3
"""Tests for server security features (CORS, rate limiting, authentication, headers)."""

from __future__ import annotations

import socket
import threading
import time
import unittest


class TestSecurityConfig(unittest.TestCase):
    """Tests for security configuration loading."""

    def setUp(self):
        """Set up test fixtures."""
        # Reset module-level state before each test
        import security_config

        security_config.reset_config()

    def tearDown(self):
        """Clean up after tests."""
        import security_config

        security_config.reset_config()

    def test_load_security_config_defaults(self) -> None:
        """Test that security config loads with correct defaults."""
        from security_config import load_security_config

        config = load_security_config()

        self.assertEqual(config.allowed_origins, ["http://localhost:8080"])
        self.assertIsNone(config.auth_token)
        self.assertEqual(config.rate_limit.max_requests, 100)
        self.assertEqual(config.rate_limit.window_seconds, 60)

    def test_load_security_config_from_env_cors(self) -> None:
        """Test CORS origins can be configured via environment."""
        import os

        os.environ["CORS_ORIGIN"] = "http://example.com,http://localhost:3000"

        from security_config import load_security_config, reset_config

        reset_config()  # Clear cache

        config = load_security_config()

        self.assertEqual(config.allowed_origins, ["http://example.com", "http://localhost:3000"])

        # Clean up
        os.environ.pop("CORS_ORIGIN", None)
        reset_config()

    def test_load_security_config_from_env_wildcard(self) -> None:
        """Test wildcard CORS origin works."""
        import os

        os.environ["CORS_ORIGIN"] = "*"

        from security_config import load_security_config, reset_config

        reset_config()

        config = load_security_config()

        self.assertEqual(config.allowed_origins, ["*"])

        os.environ.pop("CORS_ORIGIN", None)
        reset_config()

    def test_load_security_config_auth_token(self) -> None:
        """Test auth token can be configured via environment."""
        import os

        os.environ["AUTH_TOKEN"] = "test-secret-token-12345"

        from security_config import load_security_config, reset_config

        reset_config()

        config = load_security_config()

        self.assertEqual(config.auth_token, "test-secret-token-12345")

        os.environ.pop("AUTH_TOKEN", None)
        reset_config()

    def test_load_security_config_rate_limit(self) -> None:
        """Test rate limit can be configured via environment."""
        import os

        os.environ["RATE_LIMIT_MAX"] = "200"
        os.environ["RATE_LIMIT_WINDOW"] = "120"

        from security_config import load_security_config, reset_config

        reset_config()

        config = load_security_config()

        self.assertEqual(config.rate_limit.max_requests, 200)
        self.assertEqual(config.rate_limit.window_seconds, 120)

        os.environ.pop("RATE_LIMIT_MAX", None)
        os.environ.pop("RATE_LIMIT_WINDOW", None)
        reset_config()


class TestRateLimiter(unittest.TestCase):
    """Tests for the RateLimiter class."""

    def test_rate_limiter_allows_within_limit(self) -> None:
        """Test that rate limiter allows requests within limit."""
        from security_config import RateLimiter

        limiter = RateLimiter(max_requests=5, window_seconds=60)

        for _ in range(5):
            self.assertTrue(limiter.check("127.0.0.1"))

    def test_rate_limiter_blocks_over_limit(self) -> None:
        """Test that rate limiter blocks requests over limit."""
        from security_config import RateLimiter

        limiter = RateLimiter(max_requests=3, window_seconds=60)

        # Use up the limit
        for _ in range(3):
            limiter.check("127.0.0.1")

        # Next request should be blocked
        self.assertFalse(limiter.check("127.0.0.1"))

    def test_rate_limiter_separate_ips(self) -> None:
        """Test that rate limiter tracks IPs separately."""
        from security_config import RateLimiter

        limiter = RateLimiter(max_requests=2, window_seconds=60)

        # Exhaust limit for IP 1
        limiter.check("192.168.1.1")
        limiter.check("192.168.1.1")

        # IP 2 should still be allowed
        self.assertTrue(limiter.check("192.168.1.2"))
        self.assertTrue(limiter.check("192.168.1.2"))

    def test_rate_limiter_window_expiry(self) -> None:
        """Test that rate limiter expires old requests."""
        from security_config import RateLimiter

        limiter = RateLimiter(max_requests=2, window_seconds=1)

        # Use up the limit
        limiter.check("127.0.0.1")
        limiter.check("127.0.0.1")

        # Wait for window to expire
        time.sleep(1.1)

        # Should be allowed again
        self.assertTrue(limiter.check("127.0.0.1"))

    def test_rate_limiter_get_remaining(self) -> None:
        """Test getting remaining request count."""
        from security_config import RateLimiter

        limiter = RateLimiter(max_requests=10, window_seconds=60)

        self.assertEqual(limiter.get_remaining("127.0.0.1"), 10)
        limiter.check("127.0.0.1")
        self.assertEqual(limiter.get_remaining("127.0.0.1"), 9)

    def test_rate_limiter_get_reset_time(self) -> None:
        """Test getting reset time for rate limit."""
        from security_config import RateLimiter

        limiter = RateLimiter(max_requests=2, window_seconds=10)
        limiter.check("127.0.0.1")

        reset_time = limiter.get_reset_time("127.0.0.1")
        # Reset time should be positive and less than window
        self.assertGreater(reset_time, 0)
        self.assertLess(reset_time, 10)


class TestSecurityHeaders(unittest.TestCase):
    """Tests for security headers in server responses."""

    @classmethod
    def setUpClass(cls):
        """Set up test server."""
        import server

        cls.test_port = cls._find_free_port()
        cls.server = server.create_server("127.0.0.1", cls.test_port)
        cls.server_thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.server_thread.start()
        time.sleep(0.5)

    @classmethod
    def tearDownClass(cls):
        """Tear down test server."""
        cls.server.shutdown()

    @staticmethod
    def _find_free_port():
        """Find a free port for testing."""
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(("", 0))
            s.listen(1)
            return s.getsockname()[1]

    def test_response_includes_x_content_type_options(self) -> None:
        """Test that responses include X-Content-Type-Options header."""
        import urllib.request

        url = f"http://127.0.0.1:{self.test_port}/"
        req = urllib.request.Request(url)

        with urllib.request.urlopen(req, timeout=30) as response:
            self.assertIn("X-Content-Type-Options", response.headers)
            self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")

    def test_response_includes_x_frame_options(self) -> None:
        """Test that responses include X-Frame-Options header."""
        import urllib.request

        url = f"http://127.0.0.1:{self.test_port}/"
        req = urllib.request.Request(url)

        with urllib.request.urlopen(req, timeout=30) as response:
            self.assertIn("X-Frame-Options", response.headers)
            self.assertEqual(response.headers["X-Frame-Options"], "DENY")

    def test_response_includes_csp(self) -> None:
        """Test that responses include Content-Security-Policy header."""
        import urllib.request

        url = f"http://127.0.0.1:{self.test_port}/"
        req = urllib.request.Request(url)

        with urllib.request.urlopen(req, timeout=30) as response:
            self.assertIn("Content-Security-Policy", response.headers)
            self.assertIn("default-src 'self'", response.headers["Content-Security-Policy"])


class TestCORSConfiguration(unittest.TestCase):
    """Tests for CORS configuration."""

    def setUp(self):
        """Set up test fixtures."""
        self.handler_class = __import__("server").SecurityScanHandler

    def test_cors_headers_respects_configured_origin(self) -> None:
        """Test that CORS headers use configured origin."""
        import importlib
        import os

        # Temporarily set CORS origin
        original = os.environ.get("CORS_ORIGIN")
        os.environ["CORS_ORIGIN"] = "http://configured-origin.com"

        try:
            # Need to reload the module to pick up new env var
            import security_config

            security_config.reset_config()
            importlib.reload(security_config)
            importlib.reload(__import__("server"))

            from server import SecurityScanHandler

            handler = SecurityScanHandler.__new__(SecurityScanHandler)

            class MockHeaders:
                def get(self, key, default=None):
                    return default

            handler.headers = MockHeaders()
            handler.send_response = lambda code: None
            handler.send_header = lambda k, v: setattr(handler, f"header_{k}", v)
            handler.end_headers = lambda: None

            handler._send_cors_headers()

            self.assertEqual(
                getattr(handler, "header_Access-Control-Allow-Origin"),
                "http://configured-origin.com"
            )

        finally:
            if original:
                os.environ["CORS_ORIGIN"] = original
            else:
                os.environ.pop("CORS_ORIGIN", None)
            # Reset global state
            import security_config

            security_config.reset_config()


class TestAuthentication(unittest.TestCase):
    """Tests for authentication middleware."""

    def setUp(self):
        """Set up test fixtures."""
        import security_config

        security_config.reset_config()

    def tearDown(self):
        """Clean up after tests."""
        import security_config

        security_config.reset_config()

    def test_check_auth_disabled_when_no_token(self) -> None:
        """Test that auth check passes when no token is configured."""
        from server import SecurityScanHandler

        handler = SecurityScanHandler.__new__(SecurityScanHandler)

        class MockHeaders:
            def get(self, key, default=None):
                return default

        handler.headers = MockHeaders()

        # Should pass when auth is disabled (no token)
        self.assertTrue(handler._check_auth())

    def test_check_auth_rejects_missing_auth_header(self) -> None:
        """Test that auth check rejects when Authorization header missing."""
        import importlib
        import os

        os.environ["AUTH_TOKEN"] = "test-token"

        try:
            import security_config

            security_config.reset_config()
            importlib.reload(security_config)

            from server import SecurityScanHandler

            handler = SecurityScanHandler.__new__(SecurityScanHandler)

            class MockHeaders:
                def get(self, key, default=None):
                    if key == "Authorization":
                        return None
                    return default

            handler.headers = MockHeaders()

            self.assertFalse(handler._check_auth())

        finally:
            os.environ.pop("AUTH_TOKEN", None)
            import security_config

            security_config.reset_config()

    def test_check_auth_accepts_valid_token(self) -> None:
        """Test that auth check accepts valid Bearer token."""
        import importlib
        import os

        os.environ["AUTH_TOKEN"] = "my-secret-token"

        try:
            import security_config

            security_config.reset_config()
            importlib.reload(security_config)

            from server import SecurityScanHandler

            handler = SecurityScanHandler.__new__(SecurityScanHandler)

            class MockHeaders:
                def get(self, key, default=None):
                    if key == "Authorization":
                        return "Bearer my-secret-token"
                    return default

            handler.headers = MockHeaders()

            self.assertTrue(handler._check_auth())

        finally:
            os.environ.pop("AUTH_TOKEN", None)
            import security_config

            security_config.reset_config()

    def test_check_auth_rejects_invalid_token(self) -> None:
        """Test that auth check rejects invalid token."""
        import importlib
        import os

        os.environ["AUTH_TOKEN"] = "correct-token"

        try:
            import security_config

            security_config.reset_config()
            importlib.reload(security_config)

            from server import SecurityScanHandler

            handler = SecurityScanHandler.__new__(SecurityScanHandler)

            class MockHeaders:
                def get(self, key, default=None):
                    if key == "Authorization":
                        return "Bearer wrong-token"
                    return default

            handler.headers = MockHeaders()

            self.assertFalse(handler._check_auth())

        finally:
            os.environ.pop("AUTH_TOKEN", None)
            import security_config

            security_config.reset_config()


if __name__ == "__main__":
    unittest.main()
