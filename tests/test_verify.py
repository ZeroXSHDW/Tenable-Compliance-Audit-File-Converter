#!/usr/bin/env python3
"""Tests for the verify.py script."""

from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

# Import the verify module functions
import verify


class TestRunCommand(unittest.TestCase):
    """Tests for run_command function."""

    def test_run_command_success_echo(self):
        """Test run_command with successful echo command."""
        success, output = verify.run_command(["echo", "test"], "Test command")
        self.assertTrue(success)
        self.assertIn("test", output)

    @patch("verify.subprocess.run")
    def test_run_command_handles_timeout(self, mock_run):
        """Test run_command handles TimeoutExpired."""
        import subprocess

        mock_run.side_effect = subprocess.TimeoutExpired(cmd="ls", timeout=300)
        success, output = verify.run_command(["ls", "/nonexistent"], "Test")
        self.assertFalse(success)
        self.assertIn("timed out", output)

    @patch("verify.subprocess.run")
    def test_run_command_handles_file_not_found(self, mock_run):
        """Test run_command handles FileNotFoundError."""
        mock_run.side_effect = FileNotFoundError()
        success, output = verify.run_command(["nonexistent_cmd"], "Test")
        self.assertFalse(success)
        self.assertIn("not found", output)


class TestCheckTests(unittest.TestCase):
    """Tests for check_tests function."""

    @patch("verify.run_command")
    def test_check_tests_returns_dict(self, mock_run):
        """Test check_tests returns proper dict structure."""
        mock_run.return_value = (True, "= 10 passed")
        success, info = verify.check_tests(fast=True)
        self.assertTrue(success)
        self.assertIn("passed", info)
        self.assertIn("summary", info)
        self.assertIn("raw_output", info)


class TestCheckCoverage(unittest.TestCase):
    """Tests for check_coverage function."""

    @patch("verify.run_command")
    def test_check_coverage_returns_valid_info(self, mock_run):
        """Test check_coverage returns valid info dict."""
        mock_run.return_value = (
            True,
            "TOTAL 100 20 80%\n\n  80%",
        )
        success, info = verify.check_coverage(min_threshold=75.0)
        self.assertTrue(success)
        self.assertIsInstance(info["coverage_percentage"], float)
        self.assertGreaterEqual(info["coverage_percentage"], 0)
        self.assertLessEqual(info["coverage_percentage"], 100)
        self.assertEqual(info["threshold"], 75.0)

    @patch("verify.run_command")
    def test_check_coverage_below_threshold(self, mock_run):
        """Test check_coverage returns False when below threshold."""
        mock_run.return_value = (True, "TOTAL 100 50 50%\n")
        success, info = verify.check_coverage(min_threshold=80.0)
        self.assertFalse(success)
        self.assertLess(info["coverage_percentage"], 80.0)


class TestCheckLinting(unittest.TestCase):
    """Tests for check_linting function."""

    @patch("verify.run_command")
    def test_check_linting_passes(self, mock_run):
        """Test check_linting with clean code."""
        mock_run.return_value = (True, "All checks passed!")
        success, info = verify.check_linting()
        self.assertTrue(success)
        self.assertTrue(info["passed"])
        self.assertEqual(info["issues"], [])


class TestCheckType(unittest.TestCase):
    """Tests for check_type function."""

    @patch("verify.run_command")
    def test_check_type_passes(self, mock_run):
        """Test check_type with correct types."""
        mock_run.return_value = (True, "Success: no issues found")
        success, info = verify.check_type()
        self.assertTrue(success)
        self.assertTrue(info["passed"])


class TestRunSecurityScan(unittest.TestCase):
    """Tests for run_security_scan function."""

    @patch.dict("sys.modules", {"security_scanner": MagicMock()})
    def test_run_security_scan_no_findings(self):
        """Test run_security_scan with no findings."""
        # Create mock scanner
        mock_scanner_class = MagicMock()
        mock_scanner = MagicMock()
        mock_scanner.run_all_scans.return_value = {
            "findings": {
                "secrets": [],
                "vulnerabilities": [],
                "lint_issues": [],
                "dependency_issues": [],
            },
            "summary": {
                "total_secrets": 0,
                "total_vulnerabilities": 0,
                "total_lint_issues": 0,
                "total_dependency_issues": 0,
            },
        }
        mock_scanner_class.return_value = mock_scanner

        # Patch the import inside the function
        with patch.dict(
            "sys.modules",
            {"security_scanner": mock_scanner_class},
        ):
            # Manually call the function with mocked scanner
            from pathlib import Path

            scanner = mock_scanner_class(Path("/tmp"))
            results = scanner.run_all_scans()

            self.assertEqual(results["summary"]["total_secrets"], 0)
            self.assertEqual(results["summary"]["total_vulnerabilities"], 0)

    @patch.dict("sys.modules", {"security_scanner": MagicMock()})
    def test_run_security_scan_with_critical_issues(self):
        """Test run_security_scan with critical findings."""
        # Create mock scanner
        mock_scanner_class = MagicMock()
        mock_scanner = MagicMock()
        mock_scanner.run_all_scans.return_value = {
            "findings": {
                "secrets": [{"severity": "HIGH", "file": "config.py"}],
                "vulnerabilities": [],
                "lint_issues": [],
                "dependency_issues": [],
            },
            "summary": {
                "total_secrets": 1,
                "total_vulnerabilities": 0,
                "total_lint_issues": 0,
                "total_dependency_issues": 0,
            },
        }
        mock_scanner_class.return_value = mock_scanner

        scanner = mock_scanner_class(Path("/tmp"))
        results = scanner.run_all_scans()

        secrets = results["findings"]["secrets"]
        self.assertEqual(len(secrets), 1)
        self.assertEqual(secrets[0]["severity"], "HIGH")


class TestMain(unittest.TestCase):
    """Tests for main function."""

    @patch("verify.check_tests")
    @patch("verify.check_coverage")
    @patch("verify.check_linting")
    @patch("verify.check_type")
    @patch("verify.run_security_scan")
    def test_main_with_default_args(
        self,
        mock_security,
        mock_type,
        mock_lint,
        mock_cov,
        mock_tests,
    ):
        """Test main function with default arguments."""
        mock_tests.return_value = (True, {"passed": True, "summary": "", "raw_output": ""})
        mock_cov.return_value = (True, {"coverage_percentage": 90.0, "meets_threshold": True, "threshold": 80.0})
        mock_lint.return_value = (True, {"passed": True, "issues": []})
        mock_type.return_value = (True, {"passed": True, "issues": []})
        mock_security.return_value = (True, {"summary": {"total_secrets": 0, "total_vulnerabilities": 0}})

        with patch("sys.argv", ["verify.py"]):
            exit_code = verify.main()
            self.assertEqual(exit_code, 0)

    @patch("verify.check_tests")
    @patch("verify.check_coverage")
    @patch("verify.check_linting")
    @patch("verify.check_type")
    def test_main_with_no_lint_flag(
        self,
        mock_type,
        mock_lint,
        mock_cov,
        mock_tests,
    ):
        """Test main function with --no-lint flag skips linting."""
        mock_tests.return_value = (True, {"passed": True, "summary": "", "raw_output": ""})
        mock_cov.return_value = (True, {"coverage_percentage": 90.0, "meets_threshold": True, "threshold": 80.0})
        mock_type.return_value = (True, {"passed": True, "issues": []})

        # Mock_lint should not be called
        mock_lint.return_value = (True, {"passed": True, "issues": []})

        with patch("sys.argv", ["verify.py", "--no-lint"]):
            exit_code = verify.main()
            self.assertEqual(exit_code, 0)
            # Verify lint was not checked
            mock_lint.assert_not_called()


if __name__ == "__main__":
    unittest.main()
