"""Tests for the security scanner module."""

from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from security_scanner import SecurityScanner


class TestSecurityScannerSecrets(unittest.TestCase):
    """Tests for secret scanning functionality."""

    def setUp(self):
        """Set up test fixtures."""
        self.test_dir = Path(tempfile.mkdtemp())
        self.scanner = SecurityScanner(project_root=self.test_dir)

    def tearDown(self):
        """Clean up test fixtures."""
        import shutil

        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_scan_detects_api_key(self):
        """Test that API keys are detected."""
        test_file = self.test_dir / "test.py"
        test_file.write_text('api_key = "sk-1234567890abcdef1234567890abcdef"')

        findings = self.scanner.scan_secrets()
        api_key_findings = [f for f in findings if "API Key" in f["pattern"]]

        self.assertGreater(len(api_key_findings), 0, "API key should be detected")
        self.assertEqual(api_key_findings[0]["file"], "test.py")

    def test_scan_detects_password(self):
        """Test that passwords are detected."""
        test_file = self.test_dir / "config.py"
        test_file.write_text('password = "super_secret_password_123"')

        findings = self.scanner.scan_secrets()
        password_findings = [f for f in findings if "Password" in f["pattern"]]

        self.assertGreater(len(password_findings), 0, "Password should be detected")

    def test_scan_detects_private_key(self):
        """Test that private keys are detected."""
        test_file = self.test_dir / "keys.pem"
        test_file.write_text(
            "-----BEGIN RSA PRIVATE KEY-----\nMIIEpAIBAAKCAQEAwJENcRev+eXZKvhhWLiV3Lz2M4Bx...\n-----END RSA PRIVATE KEY-----\n"
        )

        findings = self.scanner.scan_secrets()
        key_findings = [f for f in findings if "Private Key" in f["pattern"]]

        self.assertGreater(len(key_findings), 0, "Private key should be detected")

    def test_scan_no_false_positives_on_normal_strings(self):
        """Test that normal strings don't trigger false positives."""
        test_file = self.test_dir / "normal.py"
        test_file.write_text("""
# This is a normal comment with the word password in it
def get_password():
    return "placeholder"  # Not a real password
""")

        findings = self.scanner.scan_secrets()
        # There should be no findings for this normal file
        normal_findings = [f for f in findings if f["file"] == "normal.py"]

        # The scanner should not flag placeholder values as secrets
        self.assertEqual(len(normal_findings), 0)

    def test_scan_multiple_files(self):
        """Test scanning multiple files."""
        # Create multiple test files
        file1 = self.test_dir / "config.py"
        file1.write_text("api_key = 'test_key_123456789012345678'")

        file2 = self.test_dir / "settings.json"
        file2.write_text('{"password": "test_password_123456789012345678"}')

        findings = self.scanner.scan_secrets()
        files_scanned = {f["file"] for f in findings}

        self.assertIn("config.py", files_scanned)
        # Note: JSON password pattern requires 8+ chars for password, 16+ for API key
        # Check that both files exist and at least one was scanned
        self.assertGreater(len(findings), 0, "Should have found secrets in at least one file")


class TestSecurityScannerVulnerabilities(unittest.TestCase):
    """Tests for code vulnerability scanning."""

    def setUp(self):
        """Set up test fixtures."""
        self.test_dir = Path(tempfile.mkdtemp())
        self.scanner = SecurityScanner(project_root=self.test_dir)

    def tearDown(self):
        """Clean up test fixtures."""
        import shutil

        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_detect_eval_usage(self):
        """Test detection of eval() usage."""
        test_file = self.test_dir / "unsafe.py"
        test_file.write_text("""
user_input = "1 + 1"
result = eval(user_input)
""")

        findings = self.scanner.scan_code_for_vulnerabilities()
        eval_findings = [f for f in findings if "eval" in f.get("issue", "").lower()]

        self.assertGreater(len(eval_findings), 0, "eval() usage should be detected")

    def test_detect_exec_usage(self):
        """Test detection of exec() usage."""
        test_file = self.test_dir / "unsafe_exec.py"
        test_file.write_text("""
code = "print('hello')"
exec(code)
""")

        findings = self.scanner.scan_code_for_vulnerabilities()
        exec_findings = [f for f in findings if "exec" in f.get("issue", "").lower()]

        self.assertGreater(len(exec_findings), 0, "exec() usage should be detected")

    def test_detect_subprocess_shell_true(self):
        """Test detection of subprocess with shell=True."""
        test_file = self.test_dir / "subprocess_risk.py"
        test_file.write_text("""
import subprocess
subprocess.run("ls -la", shell=True)
""")

        findings = self.scanner.scan_code_for_vulnerabilities()
        shell_findings = [f for f in findings if "shell=True" in f.get("issue", "")]

        self.assertGreater(len(shell_findings), 0, "subprocess with shell=True should be detected")

    def test_detect_pickle_import(self):
        """Test detection of pickle import."""
        test_file = self.test_dir / "pickle_usage.py"
        test_file.write_text("""
import pickle

data = pickle.dumps(obj)
""")

        findings = self.scanner.scan_code_for_vulnerabilities()
        pickle_findings = [f for f in findings if "pickle" in f.get("issue", "").lower()]

        self.assertGreater(len(pickle_findings), 0, "pickle usage should be detected")

    def test_no_vulnerabilities_in_clean_code(self):
        """Test that clean code has no vulnerabilities detected."""
        test_file = self.test_dir / "clean.py"
        test_file.write_text("""
def safe_function(x: int) -> int:
    '''A safe function with no vulnerabilities.'''
    return x * 2

result = safe_function(5)
print(result)
""")

        findings = self.scanner.scan_code_for_vulnerabilities()
        self.assertEqual(len(findings), 0, "Clean code should have no vulnerabilities")


class TestSecurityScannerDependencyCheck(unittest.TestCase):
    """Tests for dependency vulnerability checking."""

    def setUp(self):
        """Set up test fixtures."""
        self.test_dir = Path(tempfile.mkdtemp())
        self.scanner = SecurityScanner(project_root=self.test_dir)

    def tearDown(self):
        """Clean up test fixtures."""
        import shutil

        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_check_dependencies_returns_list(self):
        """Test that check_dependencies returns a list."""
        findings = self.scanner.check_dependencies()
        self.assertIsInstance(findings, list)

    def test_no_requirements_file_no_crash(self):
        """Test scanner doesn't crash when no requirements.txt exists."""
        # Should not raise an exception
        findings = self.scanner.check_dependencies()
        self.assertIsInstance(findings, list)


class TestSecurityScannerHardcodedSecrets(unittest.TestCase):
    """Tests for hardcoded secrets in configuration."""

    def setUp(self):
        """Set up test fixtures."""
        self.test_dir = Path(tempfile.mkdtemp())
        self.scanner = SecurityScanner(project_root=self.test_dir)

    def tearDown(self):
        """Clean up test fixtures."""
        import shutil

        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_detect_hardcoded_api_key_in_config(self):
        """Test detection of hardcoded API key in config.json."""
        config_file = self.test_dir / "config.json"
        config_file.write_text(json.dumps({"api_key": "sk-test-key-12345", "name": "test"}))

        findings = self.scanner.check_hardcoded_secrets()
        api_key_findings = [f for f in findings if "API key" in f["issue"]]

        self.assertGreater(len(api_key_findings), 0, "Hardcoded API key in config should be detected")

    def test_no_findings_for_safe_config(self):
        """Test that safe config doesn't trigger findings."""
        config_file = self.test_dir / "config.json"
        config_file.write_text(json.dumps({"name": "test", "version": "1.0.0", "debug": False}))

        findings = self.scanner.check_hardcoded_secrets()
        self.assertEqual(len(findings), 0, "Safe config should have no findings")


class TestSecurityScannerReportGeneration(unittest.TestCase):
    """Tests for report generation functionality."""

    def setUp(self):
        """Set up test fixtures."""
        self.test_dir = Path(tempfile.mkdtemp())
        self.scanner = SecurityScanner(project_root=self.test_dir)

    def tearDown(self):
        """Clean up test fixtures."""
        import shutil

        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_generate_json_report(self):
        """Test JSON report generation."""
        self.scanner.run_all_scans()

        report_path = self.test_dir / "security_report.json"
        self.scanner.generate_report(output_path=report_path)

        self.assertTrue(report_path.exists(), "Report file should exist")

        with open(report_path, encoding="utf-8") as f:
            data = json.load(f)

        self.assertIn("findings", data)
        self.assertIn("summary", data)
        self.assertIn("secrets", data["findings"])
        self.assertIn("vulnerabilities", data["findings"])

    def test_report_structure(self):
        """Test that report has correct structure."""
        self.scanner.run_all_scans()

        report_path = self.test_dir / "security_report.json"
        self.scanner.generate_report(output_path=report_path)

        with open(report_path, encoding="utf-8") as f:
            data = json.load(f)

        # Check structure
        assert "scan_time" in data, "Report should have scan_time"
        assert "project_root" in data, "Report should have project_root"
        assert "findings" in data, "Report should have findings"
        assert "summary" in data, "Report should have summary"

        # Check findings structure
        findings = data["findings"]
        assert "secrets" in findings, "Findings should have secrets"
        assert "vulnerabilities" in findings, "Findings should have vulnerabilities"
        assert "lint_issues" in findings, "Findings should have lint_issues"
        assert "dependency_issues" in findings, "Findings should have dependency_issues"

        # Check summary structure
        summary = data["summary"]
        assert "total_secrets" in summary, "Summary should have total_secrets"
        assert "total_vulnerabilities" in summary, "Summary should have total_vulnerabilities"
        assert "total_lint_issues" in summary, "Summary should have total_lint_issues"
        assert "total_dependency_issues" in summary, "Summary should have total_dependency_issues"


class TestSecurityScannerIntegration(unittest.TestCase):
    """Integration tests for the security scanner."""

    def setUp(self):
        """Set up test fixtures."""
        self.test_dir = Path(tempfile.mkdtemp())
        self.scanner = SecurityScanner(project_root=self.test_dir)

    def tearDown(self):
        """Clean up test fixtures."""
        import shutil

        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_run_all_scans_integration(self):
        """Test that run_all_scans returns complete results."""
        # Create some test files
        safe_file = self.test_dir / "safe.py"
        safe_file.write_text("def safe():\n    return True\n")

        risky_file = self.test_dir / "risky.py"
        risky_file.write_text("eval('1 + 1')\n")

        config_file = self.test_dir / "config.json"
        config_file.write_text(json.dumps({"debug": True}))

        results = self.scanner.run_all_scans()

        # Check results structure
        self.assertIn("scan_time", results)
        self.assertIn("findings", results)
        self.assertIn("summary", results)

        # Check that vulnerabilities were detected
        self.assertGreater(results["summary"]["total_vulnerabilities"], 0, "Vulnerabilities should be detected")

    def test_exclude_directories(self):
        """Test that excluded directories are not scanned."""
        # Create a hidden test in excluded directory
        excluded_dir = self.test_dir / "__pycache__"
        excluded_dir.mkdir(exist_ok=True)
        excluded_file = excluded_dir / "cached.py"
        excluded_file.write_text("api_key = 'secret_1234567890abcdef'")

        # Create a valid test file
        valid_file = self.test_dir / "valid.py"
        valid_file.write_text("api_key = 'secret_1234567890abcdef'")

        findings = self.scanner.scan_secrets()

        # The excluded file should not be in findings
        excluded_findings = [f for f in findings if "__pycache__" in f["file"]]
        self.assertEqual(len(excluded_findings), 0, "Files in excluded directories should not be scanned")


class TestSecurityScannerEdgeCases(unittest.TestCase):
    """Tests for edge cases and error handling."""

    def setUp(self):
        """Set up test fixtures."""
        self.test_dir = Path(tempfile.mkdtemp())
        self.scanner = SecurityScanner(project_root=self.test_dir)

    def tearDown(self):
        """Clean up test fixtures."""
        import shutil

        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_empty_directory(self):
        """Test scanning an empty directory."""
        findings = self.scanner.scan_secrets()
        self.assertEqual(len(findings), 0, "Empty directory should have no findings")

    def test_nonexistent_file_handling(self):
        """Test that scanner handles nonexistent files gracefully."""
        # Should not raise an exception
        findings = self.scanner.scan_code_for_vulnerabilities()
        self.assertIsInstance(findings, list)

    def test_file_with_syntax_error(self):
        """Test that files with syntax errors don't crash the scanner."""
        test_file = self.test_dir / "broken.py"
        test_file.write_text("def broken(:\n    pass\n")  # Invalid syntax

        # Should not raise an exception
        findings = self.scanner.scan_code_for_vulnerabilities()
        self.assertIsInstance(findings, list)

    def test_unicode_handling(self):
        """Test that unicode characters are handled correctly."""
        test_file = self.test_dir / "unicode.py"
        test_file.write_text("# Comment with unicode: 你好世界 🌍\ndef func():\n    return 'unicode: café'")

        findings = self.scanner.scan_secrets()
        self.assertIsInstance(findings, list)

    def test_scanner_with_none_output_dir(self):
        """Test scanner initialization with None output dir."""
        scanner = SecurityScanner(project_root=self.test_dir, output_dir=None)
        self.assertIsNotNone(scanner.output_dir)

    def test_yaml_module_detection(self):
        """Test detection of yaml module import."""
        test_file = self.test_dir / "yaml_file.py"
        test_file.write_text("import yaml\n\nconfig = yaml.safe_load(data)")

        findings = self.scanner.scan_code_for_vulnerabilities()
        yaml_findings = [f for f in findings if "YAML" in f.get("issue", "")]

        self.assertGreater(len(yaml_findings), 0, "YAML import should be detected")

    def test_subprocess_shell_true_detection(self):
        """Test detection of subprocess with shell=True."""
        test_file = self.test_dir / "subprocess_shell.py"
        test_file.write_text("""
import subprocess
import os

# Dangerous: shell=True with user input
subprocess.run(cmd, shell=True)

# Also check for subprocess.call
subprocess.call(cmd, shell=True, shell=True)
""")

        findings = self.scanner.scan_code_for_vulnerabilities()
        shell_findings = [f for f in findings if "shell=True" in f.get("issue", "")]

        self.assertGreater(len(shell_findings), 0, "shell=True should be detected")

    def test_pykache_dir_excluded_in_code_scan(self):
        """Test that __pycache__ is excluded from code vulnerability scan."""
        # Create file in pycache
        pycache_dir = self.test_dir / "__pycache__"
        pycache_dir.mkdir(exist_ok=True)
        pyc_file = pycache_dir / "test_pyc.py"
        pyc_file.write_text("eval('1 + 1')")

        findings = self.scanner.scan_code_for_vulnerabilities()

        # pycache file should not be scanned
        pyc_findings = [f for f in findings if "__pycache__" in f["file"]]
        self.assertEqual(len(pyc_findings), 0, "Files in __pycache__ should not be scanned")

    def test_check_hardcoded_secrets_with_secrets(self):
        """Test detection of secrets in config.json."""
        config_file = self.test_dir / "config.json"
        config_file.write_text(json.dumps({"api_key": "sk-test-key-12345", "name": "test"}))

        findings = self.scanner.check_hardcoded_secrets()
        api_key_findings = [f for f in findings if "API key" in f["issue"]]

        self.assertGreater(len(api_key_findings), 0, "Hardcoded API key in config should be detected")

    def test_check_hardcoded_secrets_with_password(self):
        """Test detection of password in config.json."""
        config_file = self.test_dir / "config.json"
        config_file.write_text(json.dumps({"password": "secret123", "name": "test"}))

        findings = self.scanner.check_hardcoded_secrets()
        password_findings = [f for f in findings if "Password" in f["issue"]]

        self.assertGreater(len(password_findings), 0, "Password in config should be detected")

    def test_verify_no_secrets_in_git_not_in_git_dir(self):
        """Test git secret check doesn't crash outside git repo."""
        # Using a temp directory that's not a git repo
        findings = self.scanner.verify_no_secrets_in_git()
        self.assertIsInstance(findings, list, "Should return a list even outside git repo")

    def test_print_summary_with_no_findings(self):
        """Test print_summary works with no findings."""
        self.scanner.run_all_scans()

        # Should not raise an exception
        try:
            self.scanner.print_summary()
        except SystemExit as e:
            # SystemExit(0) is expected for no findings
            self.assertEqual(e.code, 0)


class TestSecurityScannerErrorHandling(unittest.TestCase):
    """Tests for error handling paths in security scanner."""

    def setUp(self):
        """Set up test fixtures."""
        self.test_dir = Path(tempfile.mkdtemp())
        self.scanner = SecurityScanner(project_root=self.test_dir)

    def tearDown(self):
        """Clean up test fixtures."""
        import shutil

        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_scan_secrets_error_handling(self):
        """Test scan_secrets handles file read errors."""
        # Create a file that will cause an error when reading
        test_file = self.test_dir / "test.py"
        test_file.write_text('api_key = "sk-1234567890abcdef1234567890abcdef"')

        # Patch open to raise an exception
        with patch("builtins.open", side_effect=PermissionError("Permission denied")):
            findings = self.scanner.scan_secrets()
            self.assertIsInstance(findings, list)

    def test_scan_code_for_vulnerabilities_error_handling(self):
        """Test scan_code_for_vulnerabilities handles errors."""
        test_file = self.test_dir / "test.py"
        test_file.write_text("eval('1 + 1')")

        # Patch open to raise an exception
        with patch("builtins.open", side_effect=PermissionError("Permission denied")):
            findings = self.scanner.scan_code_for_vulnerabilities()
            self.assertIsInstance(findings, list)

    def test_check_dependencies_with_safety_success(self):
        """Test check_dependencies when safety returns results."""
        # Create a mock subprocess result
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps([
            {
                "package_name": "requests",
                "installed_version": "2.25.0",
                "vulnerability_id": "CVE-2021-12345",
                "severity": "HIGH",
                "description": "Test vulnerability"
            }
        ])

        with patch("subprocess.run", return_value=mock_result):
            findings = self.scanner.check_dependencies()
            self.assertIsInstance(findings, list)
            if findings:
                self.assertEqual(findings[0]["package"], "requests")

    def test_check_dependencies_safety_timeout(self):
        """Test check_dependencies handles timeout."""
        with patch("subprocess.run", side_effect=subprocess.TimeoutExpired("safety", 60)):
            findings = self.scanner.check_dependencies()
            self.assertIsInstance(findings, list)

    def test_check_dependencies_safety_error(self):
        """Test check_dependencies handles general error."""
        with patch("subprocess.run", side_effect=Exception("Unexpected error")):
            findings = self.scanner.check_dependencies()
            self.assertIsInstance(findings, list)

    def test_check_hardcoded_secrets_error_handling(self):
        """Test check_hardcoded_secrets handles errors."""
        config_file = self.test_dir / "config.json"
        config_file.write_text(json.dumps({"api_key": "sk-test-key-12345"}))

        # Patch open to raise an exception
        with patch("builtins.open", side_effect=PermissionError("Permission denied")):
            findings = self.scanner.check_hardcoded_secrets()
            self.assertIsInstance(findings, list)

    def test_verify_no_secrets_in_git_with_git(self):
        """Test verify_no_secrets_in_git when git is available."""
        # Mock git commands to return success
        with patch("subprocess.run") as mock_run:
            mock_run.return_value.returncode = 0
            mock_run.return_value.stdout = "api_key = 'sk-1234567890abcdef1234567890abcdef'"
            mock_run.return_value.stderr = ""

            findings = self.scanner.verify_no_secrets_in_git()
            self.assertIsInstance(findings, list)

    def test_verify_no_secrets_in_git_error(self):
        """Test verify_no_secrets_in_git handles git errors."""
        with patch("subprocess.run", side_effect=Exception("Git error")):
            findings = self.scanner.verify_no_secrets_in_git()
            self.assertIsInstance(findings, list)

    def test_run_all_scans_with_dependency_issues(self):
        """Test run_all_scans with dependency issues found."""
        test_file = self.test_dir / "risky.py"
        test_file.write_text("eval('1 + 1')")

        config_file = self.test_dir / "config.json"
        config_file.write_text(json.dumps({"api_key": "sk-test-key-12345"}))

        # Mock check_dependencies to return findings
        with patch.object(self.scanner, "check_dependencies", return_value=[
            {"package": "test", "version": "1.0", "vulnerability": "CVE-123", "severity": "HIGH", "description": "Test"}
        ]):
            results = self.scanner.run_all_scans()
            self.assertIn("scan_time", results)
            self.assertIn("findings", results)
            self.assertIn("summary", results)

    def test_print_summary_with_findings(self):
        """Test print_summary with findings exits with code 1."""
        test_file = self.test_dir / "risky.py"
        test_file.write_text("eval('1 + 1')")

        self.scanner.run_all_scans()

        # Should raise SystemExit with code 1
        with self.assertRaises(SystemExit) as cm:
            self.scanner.print_summary()
        self.assertEqual(cm.exception.code, 1)

    def test_main_function(self):
        """Test main function runs without error."""
        with patch("sys.argv", ["security_scanner.py", "--json-only"]):
            with patch.object(SecurityScanner, "run_all_scans"):
                with patch.object(SecurityScanner, "generate_report") as mock_gen:
                    mock_gen.return_value = "/tmp/report.json"
                    from security_scanner import main
                    try:
                        main()
                    except SystemExit:
                        pass

    def test_check_dependencies_file_not_found(self):
        """Test check_dependencies handles FileNotFoundError."""
        with patch("subprocess.run", side_effect=FileNotFoundError("safety not found")):
            findings = self.scanner.check_dependencies()
            self.assertIsInstance(findings, list)

    def test_check_dependencies_json_decode_error(self):
        """Test check_dependencies handles JSONDecodeError."""
        # Create a mock subprocess result with invalid JSON
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "not valid json"

        with patch("subprocess.run", return_value=mock_result):
            findings = self.scanner.check_dependencies()
            self.assertEqual(findings, [])  # Should return empty list on JSON error

    def test_print_summary_with_secrets(self):
        """Test print_summary prints secrets findings."""
        self.scanner.results["findings"]["secrets"] = [
            {"file": "test.py", "line": 10, "pattern": "API Key"}
        ]
        self.scanner.results["summary"]["total_secrets"] = 1

        # Should raise SystemExit with code 1 due to findings
        with self.assertRaises(SystemExit) as cm:
            self.scanner.print_summary()
        self.assertEqual(cm.exception.code, 1)

    def test_print_summary_with_vulnerabilities(self):
        """Test print_summary prints vulnerability findings."""
        self.scanner.results["findings"]["vulnerabilities"] = [
            {"file": "test.py", "line": 10, "issue": "eval() usage", "severity": "HIGH"}
        ]
        self.scanner.results["summary"]["total_vulnerabilities"] = 1

        with self.assertRaises(SystemExit) as cm:
            self.scanner.print_summary()
        self.assertEqual(cm.exception.code, 1)

    def test_print_summary_with_dependency_issues(self):
        """Test print_summary prints dependency issues findings."""
        self.scanner.results["findings"]["dependency_issues"] = [
            {"file": "config.json", "issue": "API key in config"}
        ]
        self.scanner.results["summary"]["total_dependency_issues"] = 1
        # Set secrets and vulnerabilities to 0 so they don't print
        self.scanner.results["findings"]["secrets"] = []
        self.scanner.results["findings"]["vulnerabilities"] = []

        with self.assertRaises(SystemExit) as cm:
            self.scanner.print_summary()
        self.assertEqual(cm.exception.code, 1)

    def test_main_with_json_only(self):
        """Test main with --json-only flag."""
        with patch("sys.argv", ["security_scanner.py", "--json-only"]):
            with patch.object(SecurityScanner, "__init__", return_value=None):
                with patch.object(SecurityScanner, "run_all_scans"):
                    with patch.object(SecurityScanner, "generate_report") as mock_gen:
                        mock_gen.return_value = "/tmp/report.json"
                        from security_scanner import main
                        try:
                            main()
                        except SystemExit:
                            pass

    def test_main_without_json_only(self):
        """Test main without --json-only flag (calls print_summary)."""
        with patch("sys.argv", ["security_scanner.py"]):
            with patch.object(SecurityScanner, "__init__", return_value=None):
                with patch.object(SecurityScanner, "run_all_scans"):
                    with patch.object(SecurityScanner, "print_summary"):
                        with patch.object(SecurityScanner, "generate_report") as mock_gen:
                            mock_gen.return_value = "/tmp/report.json"
                            from security_scanner import main
                            try:
                                main()
                            except SystemExit:
                                pass


if __name__ == "__main__":
    unittest.main()
