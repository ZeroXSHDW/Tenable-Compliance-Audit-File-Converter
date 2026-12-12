#!/usr/bin/env python3
"""HTTP server providing REST API endpoints for the Tenable Compliance Audit File Converter.

This module provides an HTTP API server with the following endpoints:
- GET / - Server status
- POST /security-scan - Run security scan and return results
- GET /security-report - Retrieve the latest security report
"""

from __future__ import annotations

import contextlib
import json
import logging
import sys
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from security_config import get_config, get_rate_limiter
from security_scanner import SecurityScanner

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s", handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("server")

# Project root directory
PROJECT_ROOT = Path(__file__).parent.resolve()
REPORTS_DIR = PROJECT_ROOT / "debug" / "security_reports"


class SecurityScanHandler(BaseHTTPRequestHandler):
    """HTTP request handler for security scan operations."""

    def _send_json_response(self, data: dict[str, Any], status_code: int = 200) -> None:
        """Send a JSON response.

        Args:
            data: Data to send as JSON.
            status_code: HTTP status code.
        """
        response_body = json.dumps(data, indent=2).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response_body)))

        # Security headers
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'self'")
        self.send_header("X-XSS-Protection", "1; mode=block")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")

        # CORS header (configurable origin)
        config = get_config()
        if config.allowed_origins and "*" in config.allowed_origins:
            # Only use wildcard if explicitly configured
            self.send_header("Access-Control-Allow-Origin", "*")
        elif config.allowed_origins:
            # Use the first configured origin
            cors_origin = config.allowed_origins[0]
            self.send_header("Access-Control-Allow-Origin", cors_origin)
        else:
            # Default to restricted origin, not wildcard
            self.send_header("Access-Control-Allow-Origin", "http://localhost:8080")

        # Add CORS allowed methods and headers for consistency
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")

        self.end_headers()
        self.wfile.write(response_body)

    def _send_error_response(self, message: str, status_code: int = 400) -> None:
        """Send an error response.

        Args:
            message: Error message.
            status_code: HTTP status code.
        """
        self._send_json_response(
            {"success": False, "error": message, "timestamp": datetime.now().isoformat()}, status_code
        )

    def _check_rate_limit(self) -> bool:
        """Check if the request should be rate limited.

        Returns:
            True if request should be allowed, False if rate limited.
        """
        client_ip = self.client_address[0]
        limiter = get_rate_limiter()
        return limiter.check(client_ip)

    def _check_auth(self) -> bool:
        """Check if the request has valid authentication.

        Returns:
            True if authenticated or auth is disabled, False if unauthorized.
        """
        config = get_config()

        if config.auth_token is None or config.auth_token == "":
            # Auth is disabled
            return True

        # Check Authorization header
        auth_header = self.headers.get("Authorization", "") or ""
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]  # Remove "Bearer " prefix
            return token == config.auth_token

        return False

    def _send_unauthorized_response(self) -> None:
        """Send a 401 Unauthorized response."""
        self._send_error_response("Unauthorized: valid authentication token required", 401)

    def _send_rate_limited_response(self) -> None:
        """Send a 429 Too Many Requests response."""
        self.send_response(429)
        self.send_header("Content-Type", "application/json")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        config = get_config()
        if "*" in config.allowed_origins:
            self.send_header("Access-Control-Allow-Origin", "*")
        else:
            cors_origin = config.allowed_origins[0] if config.allowed_origins else "*"
            self.send_header("Access-Control-Allow-Origin", cors_origin)
        self.end_headers()
        response = json.dumps(
            {
                "success": False,
                "error": "Rate limit exceeded",
                "retry_after": 60,
                "timestamp": datetime.now().isoformat(),
            }
        ).encode("utf-8")
        self.wfile.write(response)

    def _send_cors_headers(self) -> None:
        """Send CORS headers for OPTIONS requests."""
        config = get_config()
        self.send_response(200)

        if "*" in config.allowed_origins:
            self.send_header("Access-Control-Allow-Origin", "*")
        else:
            cors_origin = config.allowed_origins[0] if config.allowed_origins else "*"
            self.send_header("Access-Control-Allow-Origin", cors_origin)

        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def do_OPTIONS(self) -> None:
        """Handle OPTIONS requests for CORS preflight."""
        self._send_cors_headers()

    def do_GET(self) -> None:
        """Handle GET requests."""
        # Check rate limit first
        if not self._check_rate_limit():
            self._send_rate_limited_response()
            return

        # Check authentication
        if not self._check_auth():
            self._send_unauthorized_response()
            return

        parsed_path = urlparse(self.path)
        path = parsed_path.path

        if path == "/":
            self._handle_root()
        elif path == "/health":
            self._handle_health()
        elif path == "/security-report":
            self._handle_get_report()
        elif path == "/security-summary":
            self._handle_get_summary()
        else:
            self._send_error_response(f"Not found: {path}", 404)

    def do_POST(self) -> None:
        """Handle POST requests."""
        # Check rate limit first
        if not self._check_rate_limit():
            self._send_rate_limited_response()
            return

        # Check authentication
        if not self._check_auth():
            self._send_unauthorized_response()
            return

        parsed_path = urlparse(self.path)
        path = parsed_path.path

        if path == "/security-scan":
            self._handle_security_scan()
        else:
            self._send_error_response(f"Not found: {path}", 404)

    def _handle_root(self) -> None:
        """Handle root endpoint."""
        self._send_json_response(
            {
                "service": "Tenable Compliance Audit File Converter API",
                "version": "2.3.2",
                "endpoints": {
                    "GET /": "Server info",
                    "GET /health": "Health check",
                    "POST /security-scan": "Run security scan",
                    "GET /security-report": "Get latest report",
                    "GET /security-summary": "Get security summary",
                },
                "timestamp": datetime.now().isoformat(),
            }
        )

    def _handle_health(self) -> None:
        """Handle health check endpoint."""
        self._send_json_response({"status": "healthy", "timestamp": datetime.now().isoformat()})

    def _handle_security_scan(self) -> None:
        """Handle security scan endpoint."""
        try:
            # Parse request body if present
            content_length = int(self.headers.get("Content-Length", 0))
            body = b"{}"
            if content_length > 0:
                body = self.rfile.read(content_length)

            params = {}
            if body:
                with contextlib.suppress(json.JSONDecodeError):
                    params = json.loads(body)

            # Get optional parameters
            output_dir = params.get("output_dir")
            project_root = params.get("project_root")

            # Convert to Path objects if provided
            output_dir_path = Path(output_dir) if output_dir else None
            project_root_path = Path(project_root) if project_root else None

            logger.info(f"Starting security scan request from {self.client_address[0]}")

            # Create scanner with optional parameters
            scanner = SecurityScanner(project_root=project_root_path, output_dir=output_dir_path)

            # Run the scan
            results = scanner.run_all_scans()

            # Generate report
            report_path = scanner.generate_report()

            # Return success response
            self._send_json_response(
                {
                    "success": True,
                    "message": "Security scan completed",
                    "report_path": str(report_path),
                    "findings": results["findings"],
                    "summary": results["summary"],
                    "timestamp": datetime.now().isoformat(),
                }
            )

        except Exception as e:
            logger.error(f"Security scan failed: {e}")
            self._send_error_response(f"Security scan failed: {e!s}", 500)

    def _handle_get_report(self) -> None:
        """Handle get security report endpoint."""
        try:
            # Check for latest report
            report_path = REPORTS_DIR / "security_report.json"

            if not report_path.exists():
                # Try to find any report in the directory
                if REPORTS_DIR.exists():
                    reports = list(REPORTS_DIR.glob("security_report*.json"))
                    if reports:
                        report_path = reports[0]
                    else:
                        self._send_error_response("No security report found", 404)
                        return
                else:
                    self._send_error_response("No security report found. Run /security-scan first.", 404)
                    return

            with open(report_path, encoding="utf-8") as f:
                report_data = json.load(f)

            self._send_json_response({"success": True, "report_path": str(report_path), "data": report_data})

        except Exception as e:
            logger.error(f"Failed to read security report: {e}")
            self._send_error_response(f"Failed to read report: {e!s}", 500)

    def _handle_get_summary(self) -> None:
        """Handle get security summary endpoint."""
        try:
            # Create a scanner to run a quick scan
            scanner = SecurityScanner()

            # Run just the scans to get summary (don't save report)
            scanner.run_all_scans()

            self._send_json_response(
                {
                    "success": True,
                    "summary": scanner.results["summary"],
                    "total_issues": sum(scanner.results["summary"].values()),
                    "timestamp": datetime.now().isoformat(),
                }
            )

        except Exception as e:
            logger.error(f"Failed to get security summary: {e}")
            self._send_error_response(f"Failed to get summary: {e!s}", 500)

    def log_message(self, format: str, *args: Any) -> None:
        """Override to use our logger."""
        logger.info(f"{self.client_address[0]} - {format % args}")


def create_server(host: str = "0.0.0.0", port: int = 8080) -> HTTPServer:
    """Create and configure the HTTP server.

    Args:
        host: Host to bind to.
        port: Port to listen on.

    Returns:
        Configured HTTP server.
    """
    server_address = (host, port)
    httpd = HTTPServer(server_address, SecurityScanHandler)
    return httpd


def main() -> None:
    """Main entry point for the server."""
    parser = __import__("argparse").ArgumentParser(
        description="HTTP server for Tenable Compliance Audit File Converter"
    )
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8080, help="Port to listen on (default: 8080)")

    args = parser.parse_args()

    # Ensure reports directory exists
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    server = create_server(args.host, args.port)
    logger.info(f"Starting server on {args.host}:{args.port}")
    logger.info("API endpoints available:")
    logger.info(f"  GET  http://{args.host}:{args.port}/")
    logger.info(f"  GET  http://{args.host}:{args.port}/health")
    logger.info(f"  POST http://{args.host}:{args.port}/security-scan")
    logger.info(f"  GET  http://{args.host}:{args.port}/security-report")
    logger.info(f"  GET  http://{args.host}:{args.port}/security-summary")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("Server shutting down...")
        server.shutdown()


if __name__ == "__main__":
    main()
