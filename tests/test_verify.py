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


class TestCheckCoverageEdgeCases(unittest.TestCase):
    """Tests for check_coverage edge cases (lines 124-125)."""

    @patch("verify.run_command")
    def test_check_coverage_parsing_malformed_output(self, mock_run):
        """Test check_coverage handles malformed output without TOTAL line."""
        mock_run.return_value = (True, "Some output without coverage info\n")
        success, info = verify.check_coverage(min_threshold=80.0)
        self.assertFalse(success)
        self.assertEqual(info["coverage_percentage"], 0.0)
        self.assertFalse(info["meets_threshold"])

    @patch("verify.run_command")
    def test_check_coverage_parsing_invalid_percentage(self, mock_run):
        """Test check_coverage handles invalid percentage format."""
        mock_run.return_value = (True, "TOTAL 100 20 invalid%\n")
        success, info = verify.check_coverage(min_threshold=80.0)
        self.assertFalse(success)
        self.assertEqual(info["coverage_percentage"], 0.0)


class TestRunSecurityScan(unittest.TestCase):
    """Tests for run_security_scan function (lines 185-218).

    run_security_scan() imports SecurityScanner inside the function body,
    so tests patch sys.modules to control what the import resolves to.
    """

    @staticmethod
    def _make_scanner_module(scanner: MagicMock) -> MagicMock:
        """Build a fake `security_scanner` module exposing SecurityScanner."""
        module = MagicMock()
        module.SecurityScanner = MagicMock(return_value=scanner)
        return module

    @patch("verify.PROJECT_ROOT", Path("/tmp/test_project"))
    def test_run_security_scan_success_no_findings(self):
        """Test run_security_scan passes with no findings."""
        mock_scanner = MagicMock()
        mock_scanner.run_all_scans.return_value = {
            "findings": {"secrets": [], "vulnerabilities": []},
            "summary": {"total_secrets": 0, "total_vulnerabilities": 0},
        }
        fake_module = self._make_scanner_module(mock_scanner)

        with patch.dict("sys.modules", {"security_scanner": fake_module}):
            passed, report = verify.run_security_scan()

        self.assertTrue(passed)
        self.assertEqual(report["findings"], {"secrets": [], "vulnerabilities": []})
        self.assertEqual(report["summary"]["total_secrets"], 0)
        self.assertIn("verify_report.json", report["report_path"])
        mock_scanner.run_all_scans.assert_called_once()

    @patch("verify.PROJECT_ROOT", Path("/tmp/test_project"))
    def test_run_security_scan_fails_on_high_secrets(self):
        """Test run_security_scan fails when HIGH severity secrets are found."""
        mock_scanner = MagicMock()
        mock_scanner.run_all_scans.return_value = {
            "findings": {
                "secrets": [{"severity": "HIGH", "file": "config.py"}],
                "vulnerabilities": [],
            },
            "summary": {"total_secrets": 1, "total_vulnerabilities": 0},
        }
        fake_module = self._make_scanner_module(mock_scanner)

        with patch.dict("sys.modules", {"security_scanner": fake_module}):
            passed, report = verify.run_security_scan()

        self.assertFalse(passed)
        self.assertEqual(len(report["findings"]["secrets"]), 1)

    @patch("verify.PROJECT_ROOT", Path("/tmp/test_project"))
    def test_run_security_scan_passes_on_low_severity_findings(self):
        """Test run_security_scan passes when findings are not HIGH severity."""
        mock_scanner = MagicMock()
        mock_scanner.run_all_scans.return_value = {
            "findings": {
                "secrets": [{"severity": "LOW", "file": "notes.txt"}],
                "vulnerabilities": [{"severity": "MEDIUM", "package": "requests"}],
            },
            "summary": {"total_secrets": 1, "total_vulnerabilities": 1},
        }
        fake_module = self._make_scanner_module(mock_scanner)

        with patch.dict("sys.modules", {"security_scanner": fake_module}):
            passed, _report = verify.run_security_scan()

        self.assertTrue(passed)

    @patch("verify.PROJECT_ROOT", Path("/tmp/test_project"))
    def test_run_security_scan_fails_on_high_vulns(self):
        """Test run_security_scan fails when HIGH severity vulnerabilities found."""
        mock_scanner = MagicMock()
        mock_scanner.run_all_scans.return_value = {
            "findings": {
                "secrets": [],
                "vulnerabilities": [{"severity": "HIGH", "package": "requests"}],
            },
            "summary": {"total_secrets": 0, "total_vulnerabilities": 1},
        }
        fake_module = self._make_scanner_module(mock_scanner)

        with patch.dict("sys.modules", {"security_scanner": fake_module}):
            passed, _report = verify.run_security_scan()

        self.assertFalse(passed)

    @patch("verify.PROJECT_ROOT", Path("/tmp/test_project"))
    def test_run_security_scan_import_error(self):
        """Test run_security_scan returns error info when import fails (line 218)."""
        # Setting the module entry to None makes `from security_scanner import ...`
        # raise ImportError inside run_security_scan.
        with patch.dict("sys.modules", {"security_scanner": None}):
            passed, report = verify.run_security_scan()

        self.assertFalse(passed)
        self.assertIn("error", report)
        self.assertIn("Failed to import security scanner", report["error"])


class TestMainSecurityHandling(unittest.TestCase):
    """Tests for main function security scan handling (lines 298, 302-315, 329)."""

    @patch("verify.check_tests")
    @patch("verify.check_coverage")
    @patch("verify.check_linting")
    @patch("verify.check_type")
    @patch("verify.run_security_scan")
    def test_main_with_full_and_security_pass(
        self,
        mock_security,
        mock_type,
        mock_lint,
        mock_cov,
        mock_tests,
    ):
        """Test main with --full flag and security scan passing."""
        mock_tests.return_value = (True, {"passed": True, "summary": "", "raw_output": ""})
        mock_cov.return_value = (True, {"coverage_percentage": 90.0, "meets_threshold": True, "threshold": 80.0})
        mock_lint.return_value = (True, {"passed": True, "issues": []})
        mock_type.return_value = (True, {"passed": True, "issues": []})
        mock_security.return_value = (True, {
            "summary": {"total_secrets": 0, "total_vulnerabilities": 0}
        })

        with patch("sys.argv", ["verify.py", "--full"]):
            exit_code = verify.main()
            self.assertEqual(exit_code, 0)
            mock_security.assert_called_once()

    @patch("verify.check_tests")
    @patch("verify.check_coverage")
    @patch("verify.check_linting")
    @patch("verify.check_type")
    @patch("verify.run_security_scan")
    def test_main_with_full_and_security_fail(
        self,
        mock_security,
        mock_type,
        mock_lint,
        mock_cov,
        mock_tests,
    ):
        """Test main with --full flag and security scan failing."""
        mock_tests.return_value = (True, {"passed": True, "summary": "", "raw_output": ""})
        mock_cov.return_value = (True, {"coverage_percentage": 90.0, "meets_threshold": True, "threshold": 80.0})
        mock_lint.return_value = (True, {"passed": True, "issues": []})
        mock_type.return_value = (True, {"passed": True, "issues": []})
        mock_security.return_value = (False, {
            "error": "Security scan failed"
        })

        with patch("sys.argv", ["verify.py", "--full"]):
            exit_code = verify.main()
            self.assertEqual(exit_code, 1)

    @patch("verify.check_tests")
    @patch("verify.check_coverage")
    @patch("verify.check_linting")
    @patch("verify.check_type")
    def test_main_with_no_security_flag(
        self,
        mock_type,
        mock_lint,
        mock_cov,
        mock_tests,
    ):
        """Test main with --no-security flag skips security scan."""
        mock_tests.return_value = (True, {"passed": True, "summary": "", "raw_output": ""})
        mock_cov.return_value = (True, {"coverage_percentage": 90.0, "meets_threshold": True, "threshold": 80.0})
        mock_lint.return_value = (True, {"passed": True, "issues": []})
        mock_type.return_value = (True, {"passed": True, "issues": []})

        with patch("sys.argv", ["verify.py", "--no-security"]):
            exit_code = verify.main()
            self.assertEqual(exit_code, 0)

    @patch("verify.check_tests")
    @patch("verify.check_coverage")
    @patch("verify.check_linting")
    @patch("verify.check_type")
    def test_main_security_skipped_by_default(
        self,
        mock_type,
        mock_lint,
        mock_cov,
        mock_tests,
    ):
        """Test main skips security scan by default (line 317)."""
        mock_tests.return_value = (True, {"passed": True, "summary": "", "raw_output": ""})
        mock_cov.return_value = (True, {"coverage_percentage": 90.0, "meets_threshold": True, "threshold": 80.0})
        mock_lint.return_value = (True, {"passed": True, "issues": []})
        mock_type.return_value = (True, {"passed": True, "issues": []})

        with patch("sys.argv", ["verify.py"]):
            exit_code = verify.main()
            self.assertEqual(exit_code, 0)

    @patch("verify.check_tests")
    @patch("verify.check_coverage")
    @patch("verify.check_linting")
    @patch("verify.check_type")
    def test_main_with_no_type_flag(
        self,
        mock_type,
        mock_lint,
        mock_cov,
        mock_tests,
    ):
        """Test main with --no-type flag skips type checking (line 298)."""
        mock_tests.return_value = (True, {"passed": True, "summary": "", "raw_output": ""})
        mock_cov.return_value = (True, {"coverage_percentage": 90.0, "meets_threshold": True, "threshold": 80.0})
        mock_lint.return_value = (True, {"passed": True, "issues": []})

        with patch("sys.argv", ["verify.py", "--no-type"]):
            exit_code = verify.main()
            self.assertEqual(exit_code, 0)
            mock_type.assert_not_called()

    @patch("verify.check_tests")
    @patch("verify.check_coverage")
    @patch("verify.check_linting")
    @patch("verify.check_type")
    def test_main_full_but_no_security(
        self,
        mock_type,
        mock_lint,
        mock_cov,
        mock_tests,
    ):
        """Test main with --full but --no-security skips scan."""
        mock_tests.return_value = (True, {"passed": True, "summary": "", "raw_output": ""})
        mock_cov.return_value = (True, {"coverage_percentage": 90.0, "meets_threshold": True, "threshold": 80.0})
        mock_lint.return_value = (True, {"passed": True, "issues": []})
        mock_type.return_value = (True, {"passed": True, "issues": []})

        with patch("sys.argv", ["verify.py", "--full", "--no-security"]):
            exit_code = verify.main()
            self.assertEqual(exit_code, 0)


if __name__ == "__main__":
    unittest.main()
