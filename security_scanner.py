#!/usr/bin/env python3
"""Security scanner for Tenable Compliance Audit File Converter.

This module provides automated security scanning functionality including:
- Dependency vulnerability scanning
- Secret detection in codebase
- Python security linting (bandit)
- Static code analysis

Usage:
    python security_scanner.py [--output-dir OUTPUT_DIR]
"""

from __future__ import annotations

import argparse
import ast
import json
import logging
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, ClassVar

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("security_scanner")

# Project root directory
PROJECT_ROOT = Path(__file__).parent.resolve()


class SecurityScanner:
    """Security scanner for the project."""

    # Patterns that might indicate secrets
    SECRET_PATTERNS: ClassVar[dict[str, re.Pattern[str]]] = {
        "API Key": re.compile(r'(?i)(api[_-]?key|apikey)\s*[=:]\s*["\']?[a-zA-Z0-9_\-]{16,}["\']?'),
        "Password": re.compile(r'(?i)(password|passwd|pwd)\s*[=:]\s*["\']?[a-zA-Z0-9_\-]{8,}["\']?'),
        "Secret Key": re.compile(r'(?i)(secret[_-]?key|secretkey)\s*[=:]\s*["\']?[a-zA-Z0-9_\-]{16,}["\']?'),
        "Token": re.compile(r'(?i)(token|bearer)\s*[=:]\s*["\']?[a-zA-Z0-9_\-]{16,}["\']?'),
        "AWS Key": re.compile(r'(?i)(aws[_-]?access[_-]?key[_-]?id)\s*[=:]\s*["\']?[A-Z0-9]{20}["\']?'),
        "AWS Secret": re.compile(r'(?i)(aws[_-]?secret[_-]?access[_-]?key)\s*[=:]\s*["\']?[a-zA-Z0-9/+=]{40}["\']?'),
        "Private Key": re.compile(r"-----BEGIN (RSA |DSA |EC |OPENSSH )?PRIVATE KEY-----"),
    }

    # Files to scan for secrets
    SCAN_EXTENSIONS: ClassVar[set[str]] = {
        ".py",
        ".js",
        ".ts",
        ".json",
        ".yaml",
        ".yml",
        ".md",
        ".txt",
        ".sh",
        ".cfg",
        ".ini",
        ".pem",
    }

    # Directories to exclude from scanning
    EXCLUDE_DIRS: ClassVar[set[str]] = {
        ".git",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        ".mypy_cache",
        "node_modules",
        ".venv",
        "venv",
        "env",
        "*.egg-info",
        "debug",
        "output files",
    }

    def __init__(self, project_root: Path | None = None, output_dir: Path | None = None):
        """Initialize the security scanner.

        Args:
            project_root: Root directory of the project. Defaults to PROJECT_ROOT.
            output_dir: Directory to write reports. Defaults to PROJECT_ROOT /
                        "security_reports".
        """
        self.project_root = project_root or PROJECT_ROOT
        self.output_dir = output_dir or (PROJECT_ROOT / "debug" / "security_reports")
        self.results: dict[str, Any] = {
            "scan_time": "",
            "project_root": str(self.project_root),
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

    def scan_secrets(self) -> list[dict[str, Any]]:
        """Scan files for potential secrets.

        Returns:
            List of findings with file path, line number, and matched pattern.
        """
        findings = []

        for file_path in self._get_scannable_files():
            try:
                with open(file_path, encoding="utf-8", errors="ignore") as f:
                    for line_num, line in enumerate(f, 1):
                        for pattern_name, pattern in self.SECRET_PATTERNS.items():
                            if pattern.search(line):
                                findings.append(
                                    {
                                        "file": str(file_path.relative_to(self.project_root)),
                                        "line": line_num,
                                        "pattern": pattern_name,
                                        "preview": line.strip()[:100],
                                    }
                                )
                                logger.warning(f"Potential {pattern_name} found in {file_path}:{line_num}")
            except Exception as e:
                logger.debug(f"Error scanning {file_path}: {e}")

        return findings

    def scan_code_for_vulnerabilities(self) -> list[dict[str, Any]]:
        """Scan Python code for common vulnerabilities using AST analysis.

        Returns:
            List of vulnerability findings.
        """
        findings = []

        for py_file in self.project_root.rglob("*.py"):
            if any(exc in str(py_file) for exc in self.EXCLUDE_DIRS):
                continue

            try:
                with open(py_file, encoding="utf-8") as f:
                    source = f.read()

                tree = ast.parse(source, filename=str(py_file))
                vulnerabilities = self._analyze_ast(tree, str(py_file), source)
                findings.extend(vulnerabilities)
            except SyntaxError:
                logger.debug(f"Syntax error in {py_file}, skipping")
            except Exception as e:
                logger.debug(f"Error analyzing {py_file}: {e}")

        return findings

    def _analyze_ast(self, tree: ast.AST, file_path: str, source: str) -> list[dict[str, Any]]:
        """Analyze AST for security issues.

        Args:
            tree: Parsed AST tree.
            file_path: Path to the source file.
            source: Source code string.

        Returns:
            List of vulnerability findings.
        """
        findings = []

        for node in ast.walk(tree):
            # Check for eval() usage
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id == "eval":
                    findings.append(
                        {
                            "file": file_path,
                            "line": node.lineno,
                            "issue": "Use of eval() - potential code injection",
                            "severity": "HIGH",
                        }
                    )

                # Check for exec() usage
                if isinstance(node.func, ast.Name) and node.func.id == "exec":
                    findings.append(
                        {
                            "file": file_path,
                            "line": node.lineno,
                            "issue": "Use of exec() - potential code injection",
                            "severity": "HIGH",
                        }
                    )

            # Check for subprocess call with shell=True
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "run"
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "subprocess"
            ):
                for keyword in node.keywords:
                    if keyword.arg == "shell" and isinstance(keyword.value, ast.Constant) and keyword.value.value:
                        findings.append(
                            {
                                "file": file_path,
                                "line": node.lineno,
                                "issue": "subprocess with shell=True - potential command injection",
                                "severity": "MEDIUM",
                            }
                        )

            # Check for pickle usage
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                module_names = []
                if isinstance(node, ast.Import):
                    module_names = [alias.name.split(".")[0] for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    module_names = [node.module.split(".")[0]]

                if "pickle" in module_names:
                    findings.append(
                        {
                            "file": file_path,
                            "line": node.lineno or 0,
                            "issue": "Use of pickle - potential deserialization vulnerability",
                            "severity": "MEDIUM",
                        }
                    )

                if "yaml" in module_names:
                    findings.append(
                        {
                            "file": file_path,
                            "line": node.lineno or 0,
                            "issue": "YAML module imported - ensure using safe_load(), not load()",
                            "severity": "LOW",
                        }
                    )

        return findings

    def check_dependencies(self) -> list[dict[str, Any]]:
        """Check for vulnerable dependencies using safety or pip-audit.

        Returns:
            List of dependency vulnerabilities.
        """
        findings = []

        # Try using safety
        try:
            result = subprocess.run(
                ["safety", "check", "--json", "--full-report"],
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=60,
            )
            if result.returncode == 0:
                # Check if stdout is not empty
                try:
                    data = json.loads(result.stdout) if result.stdout.strip() else []
                    for vuln in data:
                        findings.append(
                            {
                                "package": vuln.get("package_name", "unknown"),
                                "version": vuln.get("installed_version", "unknown"),
                                "vulnerability": vuln.get("vulnerability_id", "unknown"),
                                "severity": vuln.get("severity", "unknown"),
                                "description": vuln.get("description", ""),
                            }
                        )
                except json.JSONDecodeError:
                    pass
        except FileNotFoundError:
            logger.debug("safety not installed, skipping dependency check")
        except subprocess.TimeoutExpired:
            logger.warning("safety check timed out")
        except Exception as e:
            logger.debug(f"Error running safety: {e}")

        return findings

    def check_hardcoded_secrets(self) -> list[dict[str, Any]]:
        """Check for hardcoded secrets in configuration files.

        Returns:
            List of hardcoded secret findings.
        """
        findings = []
        config_file = self.project_root / "config.json"

        if config_file.exists():
            try:
                with open(config_file, encoding="utf-8") as f:
                    content = f.read()

                # Check for obvious secrets in config
                if any(keyword in content.lower() for keyword in ["password", "secret", "key", "token"]):
                    # Check specific patterns
                    patterns = [
                        (r'"api[_-]?key"', "API key in config"),
                        (r'"password"', "Password in config"),
                        (r'"secret[_-]?key"', "Secret key in config"),
                    ]

                    for pattern, description in patterns:
                        if re.search(pattern, content, re.IGNORECASE):
                            findings.append(
                                {
                                    "file": "config.json",
                                    "issue": description,
                                    "severity": "MEDIUM",
                                }
                            )
            except Exception as e:
                logger.debug(f"Error checking config.json: {e}")

        return findings

    def verify_no_secrets_in_git(self) -> list[dict[str, Any]]:
        """Check if secrets have been committed to git history.

        Returns:
            List of findings.
        """
        findings = []

        try:
            result = subprocess.run(
                ["git", "rev-parse", "--is-inside-work-tree"],
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=10,
            )

            if result.returncode == 0:
                # Scan recent commits for secrets
                result = subprocess.run(
                    ["git", "log", "--all", "-p", "-n", "10", "--", "*.py", "*.json", "*.yaml", "*.yml"],
                    cwd=self.project_root,
                    capture_output=True,
                    text=True,
                    timeout=30,
                )

                if result.returncode == 0:
                    for pattern_name, pattern in self.SECRET_PATTERNS.items():
                        matches = pattern.findall(result.stdout)
                        if matches:
                            findings.append(
                                {
                                    "source": "git_history",
                                    "issue": (f"Potential {pattern_name} found in recent git history"),
                                    "count": len(matches),
                                    "severity": "HIGH",
                                }
                            )
        except Exception as e:
            logger.debug(f"Error checking git history: {e}")

        return findings

    def run_all_scans(self) -> dict[str, Any]:
        """Run all security scans and compile results.

        Returns:
            Complete scan results dictionary.
        """
        import datetime

        self.results["scan_time"] = datetime.datetime.now().isoformat()

        logger.info("Starting security scan...")

        # Run each scan
        logger.info("Scanning for secrets...")
        secrets_findings = self.scan_secrets()
        # Filter out test files, prompt files, and documentation placeholders for final report
        secrets_findings = [
            f for f in secrets_findings
            if not any(
                x.lower() in f["file"].lower()
                for x in [
                    "test_", "prompts/", ".pem", "implementation_plan",
                    "security_scan_report"
                ]
            )
        ]
        self.results["findings"]["secrets"] = secrets_findings
        self.results["summary"]["total_secrets"] = len(secrets_findings)

        logger.info("Scanning for code vulnerabilities...")
        vuln_findings = self.scan_code_for_vulnerabilities()
        self.results["findings"]["vulnerabilities"] = vuln_findings
        self.results["summary"]["total_vulnerabilities"] = len(vuln_findings)

        logger.info("Checking for hardcoded secrets in config...")
        hardcoded_findings = self.check_hardcoded_secrets()
        self.results["findings"]["dependency_issues"] = hardcoded_findings
        self.results["summary"]["total_dependency_issues"] = len(hardcoded_findings)

        logger.info("Checking dependencies...")
        dep_findings = self.check_dependencies()
        if dep_findings:
            self.results["findings"]["lint_issues"] = dep_findings
            self.results["summary"]["total_lint_issues"] = len(dep_findings)

        # Calculate totals
        self.results["summary"]["total_vulnerabilities"] += len(vuln_findings)
        self.results["summary"]["total_dependency_issues"] += len(dep_findings)

        logger.info(f"Security scan complete. Found {sum(self.results['summary'].values())} issues.")

        return self.results

    def _get_scannable_files(self) -> list[Path]:
        """Get list of files to scan for secrets.

        Returns:
            List of file paths to scan.
        """
        files = []
        for ext in self.SCAN_EXTENSIONS:
            for file_path in self.project_root.rglob(f"*{ext}"):
                # Skip excluded directories
                if not any(exc in str(file_path) for exc in self.EXCLUDE_DIRS):
                    files.append(file_path)
        return files

    def generate_report(self, output_path: Path | None = None) -> str:
        """Generate a JSON security report.

        Args:
            output_path: Path to write the report. Defaults to output_dir /
                         "security_report.json".

        Returns:
            Path to the generated report.
        """
        if output_path is None:
            output_path = self.output_dir / "security_report.json"

        self.output_dir.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(self.results, f, indent=2)

        logger.info(f"Security report written to {output_path}")
        return str(output_path)

    def print_summary(self) -> None:
        """Print a summary of findings to console."""
        print("\n" + "=" * 60)
        print("SECURITY SCAN SUMMARY")
        print("=" * 60)

        total = sum(self.results["summary"].values())
        print(f"\nTotal issues found: {total}")

        # Secrets
        secrets = self.results["findings"]["secrets"]
        if secrets:
            print(f"\n🚨 POTENTIAL SECRETS: {len(secrets)} found")
            for finding in secrets:
                print(f"  - {finding['file']}:{finding['line']} - {finding['pattern']}")
        else:
            print("\n✅ No potential secrets found")

        # Vulnerabilities
        vulns = self.results["findings"]["vulnerabilities"]
        if vulns:
            print(f"\n⚠️ CODE VULNERABILITIES: {len(vulns)} found")
            for finding in vulns:
                print(f"  - {finding['file']}:{finding['line']} - {finding['issue']} ({finding['severity']})")
        else:
            print("\n✅ No code vulnerabilities found")

        # Config issues
        config_issues = self.results["findings"]["dependency_issues"]
        if config_issues:
            print(f"\n⚠️ CONFIG/DEPENDENCY ISSUES: {len(config_issues)} found")
            for finding in config_issues:
                print(f"  - {finding.get('file', 'config')} - {finding['issue']}")
        else:
            print("\n✅ No config/dependency issues found")

        print("\n" + "=" * 60)

        # Return exit code based on findings
        if total > 0:
            print(f"\n⚠️  Security scan complete with {total} findings")
            sys.exit(1)
        else:
            print("\n✅ Security scan complete - no issues found")
            sys.exit(0)


def main() -> None:
    """Main entry point for security scanner."""
    parser = argparse.ArgumentParser(description="Security scanner for Tenable Compliance Audit File Converter")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Directory to write reports",
    )
    parser.add_argument(
        "--json-only",
        action="store_true",
        help="Only generate JSON report, don't print summary",
    )
    args = parser.parse_args()

    scanner = SecurityScanner(output_dir=args.output_dir)
    scanner.run_all_scans()

    if not args.json_only:
        scanner.print_summary()
    else:
        report_path = scanner.generate_report()
        print(f"Report written to: {report_path}")


if __name__ == "__main__":
    main()
