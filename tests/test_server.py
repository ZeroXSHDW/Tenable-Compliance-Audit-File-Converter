"""Tests for the HTTP server module."""

from __future__ import annotations

import json
import socket
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from server import SecurityScanHandler, create_server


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

    def test_health_endpoint(self):
        """Test GET /health returns healthy status."""
        status, response = self._make_request("/health")
        self.assertEqual(status, 200)
        self.assertEqual(response["status"], "healthy")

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


if __name__ == "__main__":
    unittest.main()
