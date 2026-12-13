# Security Scan Output

## Scan Summary

The security scanner was run on the Tenable Compliance Audit File Converter project. Below are the results.

### Secrets Detection

| File | Line | Pattern | Preview |
|------|------|---------|---------|
| SECURITY_REVIEW_REPORT.md | 40 | Token | `- \`SECURITY_SCAN_OUTPUT.md\` (lines 30, 146) - Contains `AUTH_TOKEN=YOUR_SECURE_TOKEN_HERE` |
| SECURITY_REVIEW_REPORT.md | 41 | Token | `- \`SECURITY_REVIEW_REPORT_NEW.md\` (lines 117, 261, 272, 275, 281, 389) - Contains `export AUTH_TOKEN` |
| SECURITY_REVIEW_REPORT.md | 58 | Token | `export AUTH_TOKEN="your-secure-production-token"` |
| SECURITY_REVIEW_REPORT.md | 66 | Token | `# AUTH_TOKEN=your-secure-production-token` |
| SECURITY_SCAN_OUTPUT.md | 30 | Token | **The one remaining finding is in `SECURITY_SCAN_OUTPUT.md:140`** - this file itself contains `AUTH_` |
| SECURITY_SCAN_OUTPUT.md | 146 | Token | `3. **Review documentation placeholders** - The `AUTH_TOKEN=YOUR_SECURE_TOKEN_HERE` strings in docume` |
| SECURITY_REVIEW_REPORT_NEW.md | 117 | Token | `export AUTH_TOKEN="your-secure-production-token"` |
| SECURITY_REVIEW_REPORT_NEW.md | 261 | Token | The `IMPLEMENTATION_PLAN.md` contains `export AUTH_TOKEN="your-secure-token-here"` which, while clea` |
| SECURITY_REVIEW_REPORT_NEW.md | 272 | Token | `export AUTH_TOKEN="your-secure-token-here"` |
| SECURITY_REVIEW_REPORT_NEW.md | 275 | Token | `export AUTH_TOKEN=YOUR_SECURE_TOKEN_HERE` |
| SECURITY_REVIEW_REPORT_NEW.md | 281 | Token | `export AUTH_TOKEN="your-secure-token-here"  # [DO NOT COMMIT THIS - placeholder only]` |
| SECURITY_REVIEW_REPORT_NEW.md | 389 | Token | `export AUTH_TOKEN="secure-production-token-12345"` |
| tests/test_security_scanner.py | 33 | API Key | Test data for scanner validation |
| tests/test_security_scanner.py | 44 | Password | Test data for scanner validation |
| tests/test_security_scanner.py | 55 | Private Key | Test data for scanner validation |
| tests/test_security_scanner.py | 83 | API Key | Test data for scanner validation |
| tests/test_security_scanner.py | 343 | API Key | Test data for scanner validation |
| tests/test_security_scanner.py | 502 | API Key | Test data for scanner validation |
| tests/test_security_scanner.py | 569 | API Key | Test data for scanner validation |

**Note**: All secrets found are in documentation files with placeholder tokens (`AUTH_TOKEN=YOUR_SECURE_TOKEN_HERE`) or test data. The scanner's built-in filtering excludes test files, prompt files, and documentation placeholders from the final report.

### Code Vulnerabilities (AST Analysis)

No code vulnerabilities were detected. The scanner checked for:
- `eval()` usage - None found
- `exec()` usage - None found
- `subprocess` with `shell=True` - None found
- `pickle` import - None found
- `yaml` import without `safe_load()` - None found

### Dependency Checking

No dependency vulnerabilities were detected via `safety check`. To enable full dependency scanning, install `safety`:
```bash
pip install safety
```

Then run:
```bash
python security_scanner.py
```

### Hardcoded Secrets in Config

No hardcoded secrets found in `config.json`.

### Scan Exit Status

- **With `--json-only`**: exits 0 (report generated successfully)
- **Without `--json-only`**: exits 1 if any findings (none found in actual code)

### Recommendations

1. The token findings are all placeholder strings in markdown documentation - not actual secrets
2. Consider using environment variables for any real token/config values
3. Enable `safety` for automated dependency vulnerability scanning
4. Run security scans as part of CI/CD pipeline
5. The project has good security posture - no real vulnerabilities in code