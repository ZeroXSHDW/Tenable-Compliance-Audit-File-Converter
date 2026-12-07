#!/usr/bin/env python3
"""Verification script for the Tenable Compliance Audit File Converter.

Runs a comprehensive verification cycle including tests, coverage, type checking,
linting, and optional security scanning.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Any

# Project root directory
PROJECT_ROOT = Path(__file__).parent.resolve()


def run_command(cmd: list[str], description: str) -> tuple[bool, str]:
    """Run a command and return success status and output.

    Args:
        cmd: Command and arguments to run.
        description: Human-readable description of the command.

    Returns:
        Tuple of (success, output) where success is True if command exited with 0.
    """
    print(f"\n{'=' * 60}")
    print(f"Running: {description}")
    print(f"Command: {' '.join(cmd)}")
    print("=" * 60)

    try:
        result = subprocess.run(
            cmd,
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=300,  # 5 minute timeout
        )
        output = result.stdout + result.stderr
        success = result.returncode == 0
        return success, output
    except subprocess.TimeoutExpired:
        return False, "Command timed out after 300 seconds"
    except FileNotFoundError:
        return False, f"Command not found: {cmd[0]}"


def check_tests(fast: bool = False) -> tuple[bool, dict[str, Any]]:
    """Run pytest and return results.

    Args:
        fast: If True, skip slow tests using -m "not slow" marker.

    Returns:
        Tuple of (success, info dict with test details).
    """
    cmd = [
        "python3",
        "-m",
        "pytest",
        "tests/",
        "-v",
        "--no-header",
        "-q",
    ]

    if fast:
        cmd.extend(["-m", "not slow"])

    success, output = run_command(cmd, "Running tests")

    # Parse output for summary
    lines = output.strip().split("\n")
    summary_line = ""
    for line in lines:
        if "passed" in line or "failed" in line or "error" in line:
            summary_line = line

    info = {
        "passed": "passed" in output and "failed" not in output.split("passed")[0][-50:],
        "summary": summary_line,
        "raw_output": output,
    }

    return success, info


def check_coverage(min_threshold: float = 80.0) -> tuple[bool, dict[str, Any]]:
    """Run coverage check and return results.

    Args:
        min_threshold: Minimum coverage percentage required.

    Returns:
        Tuple of (success, info dict with coverage details).
    """
    cmd = [
        "python3",
        "-m",
        "pytest",
        "tests/",
        "--cov=.",
        "--cov-report=term-missing",
        "-q",
    ]

    _success, output = run_command(cmd, "Running coverage check")

    # Parse coverage percentage from output
    coverage_pct = 0.0
    for line in output.split("\n"):
        if "TOTAL" in line and "%" in line:
            try:
                # Format: "TOTAL                               4117    233    94%"
                parts = line.split()
                for part in parts:
                    if "%" in part:
                        coverage_pct = float(part.replace("%", ""))
                        break
            except (ValueError, IndexError):
                pass
            break

    meets_threshold = coverage_pct >= min_threshold

    info = {
        "coverage_percentage": coverage_pct,
        "meets_threshold": meets_threshold,
        "threshold": min_threshold,
        "raw_output": output,
    }

    return meets_threshold, info


def check_linting() -> tuple[bool, dict[str, Any]]:
    """Run ruff linting and return results.

    Returns:
        Tuple of (success, info dict with lint details).
    """
    cmd = ["python3", "-m", "ruff", "check", "."]

    success, output = run_command(cmd, "Running ruff linting")

    info = {
        "passed": success,
        "issues": [] if success else output.strip().split("\n"),
        "raw_output": output,
    }

    return success, info


def check_type() -> tuple[bool, dict[str, Any]]:
    """Run mypy type checking and return results.

    Returns:
        Tuple of (success, info dict with type check details).
    """
    cmd = ["python3", "-m", "mypy", "."]

    success, output = run_command(cmd, "Running mypy type checking")

    info = {
        "passed": success,
        "issues": [] if success else output.strip().split("\n"),
        "raw_output": output,
    }

    return success, info


def run_security_scan() -> tuple[bool, dict[str, Any]]:
    """Run security scanner and return results.

    Returns:
        Tuple of (success, info dict with security scan details).
    """
    # Import the security scanner
    try:
        from security_scanner import SecurityScanner

        print(f"\n{'=' * 60}")
        print("Running security scan")
        print("=" * 60)

        scanner = SecurityScanner(project_root=PROJECT_ROOT)

        # Run the scan
        results = scanner.run_all_scans()

        report = {
            "findings": results["findings"],
            "summary": results["summary"],
            "report_path": str(
                PROJECT_ROOT / "debug" / "security_reports" / "verify_report.json"
            ),
        }

        # Scan is considered passed if no HIGH severity secrets or vulnerabilities
        secrets = results["findings"].get("secrets", [])
        vulns = results["findings"].get("vulnerabilities", [])

        # Check severity - the scanner uses "HIGH" for critical issues
        critical_secrets = [s for s in secrets if s.get("severity") == "HIGH"]
        critical_vulns = [v for v in vulns if v.get("severity") == "HIGH"]

        passed = len(critical_secrets) == 0 and len(critical_vulns) == 0

        return passed, report

    except ImportError as e:
        return False, {"error": f"Failed to import security scanner: {e}"}


def main() -> int:
    """Main entry point for verification script.

    Returns:
        Exit code (0 for success, 1 for failure).
    """
    parser = argparse.ArgumentParser(
        description="Verify the codebase passes all quality checks.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--fast",
        action="store_true",
        help="Skip slow tests",
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="Run all verification steps including security scan",
    )
    parser.add_argument(
        "--no-lint",
        action="store_true",
        help="Skip linting checks",
    )
    parser.add_argument(
        "--no-type",
        action="store_true",
        help="Skip type checking",
    )
    parser.add_argument(
        "--no-security",
        action="store_true",
        help="Skip security scan",
    )

    args = parser.parse_args()

    print("=" * 60)
    print("VERIFICATION CYCLE")
    print("=" * 60)

    results: dict[str, Any] = {}
    all_passed = True

    # 1. Run tests
    test_success, test_info = check_tests(fast=args.fast)
    results["tests"] = test_info
    all_passed = all_passed and test_success
    status = "PASS" if test_success else "FAIL"
    print(f"\n✓ Tests: {status}")

    # 2. Check coverage
    cov_success, cov_info = check_coverage()
    results["coverage"] = cov_info
    all_passed = all_passed and cov_success
    pct = cov_info["coverage_percentage"]
    print(f"✓ Coverage: {pct:.1f}% (threshold: {cov_info['threshold']}%)")

    # 3. Run linting (unless skipped)
    if not args.no_lint:
        lint_success, lint_info = check_linting()
        results["linting"] = lint_info
        all_passed = all_passed and lint_success
        status = "PASS" if lint_success else "FAIL"
        print(f"✓ Linting: {status}")
    else:
        print("✓ Linting: SKIPPED")

    # 4. Run type checking (unless skipped)
    if not args.no_type:
        type_success, type_info = check_type()
        results["type_checking"] = type_info
        all_passed = all_passed and type_success
        status = "PASS" if type_success else "FAIL"
        print(f"✓ Type Checking: {status}")
    else:
        print("✓ Type Checking: SKIPPED")

    # 5. Run security scan (if full mode or not explicitly skipped)
    if args.full and not args.no_security:
        sec_success, sec_info = run_security_scan()
        results["security"] = sec_info
        all_passed = all_passed and sec_success
        if "summary" in sec_info:
            s = sec_info["summary"]
            status = "PASS" if sec_success else "FAIL"
            secrets = s.get("total_secrets", 0)
            vulns = s.get("total_vulnerabilities", 0)
            print(
                f"✓ Security Scan: {status} "
                f"(secrets: {secrets}, vulnerabilities: {vulns})"
            )
        else:
            print(f"✓ Security Scan: FAILED - {sec_info.get('error', 'Unknown error')}")
    else:
        print("✓ Security Scan: SKIPPED (use --full to enable)")

    # Summary
    print("\n" + "=" * 60)
    print("VERIFICATION SUMMARY")
    print("=" * 60)
    for step, info in results.items():
        if step in ["tests", "coverage"]:
            status = "PASS" if info.get("passed", info.get("meets_threshold", False)) else "FAIL"
        elif step in ["linting", "type_checking"]:
            status = "PASS" if info.get("passed") else "FAIL"
        else:
            status = "PASS"  # Security handled above
        print(f"  {step:15} {status}")

    overall = "PASS" if all_passed else "FAIL"
    print(f"\nOverall: {overall}")
    print("=" * 60)

    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
