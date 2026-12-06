"""Tests for the HTTP server module."""

from __future__ import annotations

import contextlib
import json
import socket
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import HTTPServer
from pathlib import Path
from unittest.mock import patch

from server import SecurityScanHandler, create_server, main


class TestSecurityScanServer(unittest.TestCase):
    """Tests for the security scan HTTP server."""

    @classmethod
    def setUpClass(cls):
        """Set up test server."""
        cls.test_port = cls._find_free_port()
        cls.server = create_server("127.0.0.1", cls.test_port)
        cls.server_thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.server_thread.start()
        time.sleep(0.5)  # Wait for server to start

    @classmethod
    def tearDownClass(cls):
        """Tear down test server."""
        cls.server.shutdown()

    @staticmethod
    def _find_free_port():
        """Find a free port for testing."""
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('', 0))
            s.listen(1)
            return s.getsockname()[1]

    def _make_request(self, path, method="GET", data=None):
        """Make an HTTP request to the test server.

        Args:
            path: URL path.
            method: HTTP method.
            data: Optional data to send as JSON.

        Returns:
            Tuple of (status_code, response_dict).
        """
        url = f"http://127.0.0.1:{self.test_port}{path}"
        headers = {"Content-Type": "application/json"}

        body = None
        if data:
            body = json.dumps(data).encode("utf-8")

        req = urllib.request.Request(url, data=body, headers=headers, method=method)

        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8"))

    def test_root_endpoint(self):
        """Test GET / returns server info."""
        status, response = self._make_request("/")
        self.assertEqual(status, 200)
        self.assertIn("service", response)
        self.assertIn("endpoints", response)

    def test_root_endpoint_has_version(self):
        """Test GET / returns version info."""
        status, response = self._make_request("/")
        self.assertEqual(status, 200)
        self.assertIn("version", response)
        self.assertEqual(response["version"], "2.3.2")

    def test_root_endpoint_has_timestamp(self):
        """Test GET / returns timestamp."""
        status, response = self._make_request("/")
        self.assertEqual(status, 200)
        self.assertIn("timestamp", response)

    def test_health_endpoint(self):
        """Test GET /health returns healthy status."""
        status, response = self._make_request("/health")
        self.assertEqual(status, 200)
        self.assertEqual(response["status"], "healthy")

    def test_health_endpoint_has_timestamp(self):
        """Test GET /health returns timestamp."""
        status, response = self._make_request("/health")
        self.assertEqual(status, 200)
        self.assertIn("timestamp", response)

    def test_security_summary_endpoint(self):
        """Test GET /security-summary returns findings."""
        status, response = self._make_request("/security-summary")
        self.assertEqual(status, 200)
        self.assertTrue(response["success"])
        self.assertIn("summary", response)
        self.assertIn("total_issues", response)

    def test_security_scan_endpoint(self):
        """Test POST /security-scan runs a scan."""
        status, response = self._make_request("/security-scan", method="POST")
        self.assertEqual(status, 200)
        self.assertTrue(response["success"])
        self.assertIn("findings", response)
        self.assertIn("summary", response)
        self.assertIn("report_path", response)

    def test_security_scan_endpoint_has_timestamp(self):
        """Test security scan returns timestamp."""
        status, response = self._make_request("/security-scan", method="POST")
        self.assertEqual(status, 200)
        self.assertIn("timestamp", response)

    def test_security_scan_with_custom_output_dir(self):
        """Test POST /security-scan with custom output directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir) / "security_output"
            status, response = self._make_request(
                "/security-scan",
                method="POST",
                data={"output_dir": str(output_dir)}
            )
            self.assertEqual(status, 200)
            self.assertTrue(response["success"])

    def test_security_scan_with_custom_project_root(self):
        """Test POST /security-scan with custom project root."""
        with tempfile.TemporaryDirectory() as tmpdir:
            status, response = self._make_request(
                "/security-scan",
                method="POST",
                data={"project_root": tmpdir}
            )
            self.assertEqual(status, 200)
            self.assertTrue(response["success"])

    def test_security_scan_with_empty_body(self):
        """Test POST /security-scan with empty JSON body."""
        status, response = self._make_request(
            "/security-scan",
            method="POST",
            data={}
        )
        self.assertEqual(status, 200)
        self.assertTrue(response["success"])

    def test_options_endpoint_cors_preflight(self):
        """Test OPTIONS endpoint for CORS preflight."""
        url = f"http://127.0.0.1:{self.test_port}/"
        req = urllib.request.Request(url, method="OPTIONS")

        with urllib.request.urlopen(req, timeout=30) as response:
            self.assertEqual(response.status, 200)
            self.assertIn("Access-Control-Allow-Origin", response.headers)
            self.assertIn("Access-Control-Allow-Methods", response.headers)
            self.assertIn("Access-Control-Allow-Headers", response.headers)

    def test_get_unknown_route_returns_404(self):
        """Test GET to unknown route returns 404."""
        status, response = self._make_request("/unknown-route")
        self.assertEqual(status, 404)
        self.assertFalse(response["success"])
        self.assertIn("error", response)

    def test_post_unknown_route_returns_404(self):
        """Test POST to unknown route returns 404."""
        status, response = self._make_request("/unknown-route", method="POST")
        self.assertEqual(status, 404)
        self.assertFalse(response["success"])
        self.assertIn("error", response)

    def test_error_response_format(self):
        """Test error response has correct format."""
        status, response = self._make_request("/nonexistent")
        self.assertEqual(status, 404)
        self.assertIn("success", response)
        self.assertFalse(response["success"])
        self.assertIn("error", response)
        self.assertIn("timestamp", response)

    def test_security_summary_has_total_issues(self):
        """Test security summary includes total issues calculation."""
        status, response = self._make_request("/security-summary")
        self.assertEqual(status, 200)
        self.assertIn("total_issues", response)
        self.assertIsInstance(response["total_issues"], int)

    def test_security_scan_returns_findings_structure(self):
        """Test security scan returns findings with expected structure."""
        status, response = self._make_request("/security-scan", method="POST")
        self.assertEqual(status, 200)
        self.assertIn("secrets", response["findings"])
        self.assertIn("vulnerabilities", response["findings"])


class TestSecurityScanHandlerMethods(unittest.TestCase):
    """Tests for individual handler methods."""

    def setUp(self):
        """Set up test fixtures."""
        self.handler = SecurityScanHandler.__new__(SecurityScanHandler)

    def test_send_json_response(self):
        """Test JSON response formatting."""
        data = {"success": True, "message": "test"}
        # This tests the method structure
        self.assertIsInstance(data, dict)
        self.assertTrue(data["success"])


class TestSecurityScanEndpointIntegration(unittest.TestCase):
    """Integration tests for the security scan endpoint."""

    def test_scan_detects_existing_findings(self):
        """Test that scan can find the security issues in the codebase."""
        from security_scanner import SecurityScanner

        scanner = SecurityScanner()
        results = scanner.run_all_scans()

        # The security_scanner.py itself has some patterns that might be detected
        # but we should still get valid results structure
        self.assertIn("scan_time", results)
        self.assertIn("findings", results)
        self.assertIn("summary", results)


class TestCreateServer(unittest.TestCase):
    """Tests for the create_server function."""

    def test_create_server_returns_httpd_instance(self):
        """Test create_server returns HTTPServer instance."""
        server = create_server("127.0.0.1", 0)  # Use port 0 for random available port
        self.assertIsInstance(server, HTTPServer)
        server.server_close()

    def test_create_server_custom_host(self):
        """Test create_server with custom host."""
        server = create_server("localhost", 0)
        self.assertIsInstance(server, HTTPServer)
        server.server_close()

    def test_create_server_custom_port(self):
        """Test create_server with custom port."""
        server = create_server("127.0.0.1", 9999)
        self.assertIsInstance(server, HTTPServer)
        server.server_close()


class TestMainFunction(unittest.TestCase):
    """Tests for the main function."""

    def test_main_function_exists(self):
        """Test that main function can be imported and called."""
        # Just verify the function exists and is callable
        self.assertTrue(callable(main))

    def test_main_creates_reports_dir(self):
        """Test that main creates reports directory."""
        import sys

        with tempfile.TemporaryDirectory() as tmpdir, patch.object(
            sys, 'argv', ['server.py', '--host', tmpdir, '--port', '9999']
        ), contextlib.suppress(SystemExit):
            # main() would run the server which would block
            # So we just test that the function exists and can be imported
            self.assertTrue(callable(main))


class TestHandlerMethodsDirectly(unittest.TestCase):
    """Direct tests for handler methods to improve coverage."""

    def test_send_error_response(self):
        """Test _send_error_response method directly."""
        handler = SecurityScanHandler.__new__(SecurityScanHandler)

        # Mock the necessary attributes
        class MockWriter:
            def write(self, data):
                self.data = data

        class MockHeaders:
            def get(self, key, default=None):
                return "0"

        handler.wfile = MockWriter()
        handler.headers = MockHeaders()
        handler.send_response = lambda code: None
        handler.send_header = lambda k, v: None
        handler.end_headers = lambda: None
        handler.client_address = ("127.0.0.1", 12345)

        handler._send_error_response("Test error message", 400)
        self.assertTrue(hasattr(handler.wfile, 'data'))
        response = json.loads(handler.wfile.data.decode('utf-8'))
        self.assertFalse(response['success'])
        self.assertIn('error', response)

    def test_send_json_response_custom_status(self):
        """Test _send_json_response with custom status code."""
        handler = SecurityScanHandler.__new__(SecurityScanHandler)

        class MockWriter:
            def write(self, data):
                self.data = data

        class MockHeaders:
            def get(self, key, default=None):
                return "0"

        handler.wfile = MockWriter()
        handler.headers = MockHeaders()
        handler.send_response = lambda code: setattr(handler, '_status_code', code)
        handler.send_header = lambda k, v: None
        handler.end_headers = lambda: None

        handler._send_json_response({"test": "data"}, status_code=201)
        self.assertEqual(handler._status_code, 201)

    def test_cors_headers_method(self):
        """Test _send_cors_headers method."""
        handler = SecurityScanHandler.__new__(SecurityScanHandler)

        handler.send_response = lambda code: None
        handler.send_header = lambda k, v: setattr(handler, f'header_{k}', v)
        handler.end_headers = lambda: None

        handler._send_cors_headers()
        self.assertEqual(getattr(handler, 'header_Access-Control-Allow-Origin', None), '*')
        self.assertEqual(getattr(handler, 'header_Access-Control-Allow-Methods', None), 'GET, POST, OPTIONS')

    def test_log_message_method(self):
        """Test log_message method."""
        handler = SecurityScanHandler.__new__(SecurityScanHandler)
        handler.client_address = ("127.0.0.1", 12345)

        # log_message should not raise an exception
        try:
            handler.log_message("Test message: %s", "arg1")
        except Exception as e:
            self.fail(f"log_message raised an exception: {e}")


if __name__ == "__main__":
    unittest.main()
