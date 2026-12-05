# Security Scan Command

Run a comprehensive security scan on the project and return results via HTTP endpoint.

## Purpose

Execute the built-in security scanner to detect:
- Potential secrets (API keys, passwords, tokens, private keys)
- Code vulnerabilities (eval, exec, subprocess with shell=True, pickle usage)
- Hardcoded secrets in configuration files
- Dependency vulnerabilities

## Usage

```
POST /security-scan
```

### Request Body

```json
{
  "project_root": "/path/to/project",   // Optional, defaults to current directory
  "output_dir": "/path/to/output"        // Optional, defaults to ./debug/security_reports
}
```

## Workflow

1. **Initialize Scanner** - Create SecurityScanner instance with optional parameters
2. **Run All Scans** - Execute secret detection, vulnerability scanning, dependency checks
3. **Generate Report** - Write results to JSON file
4. **Return Results** - Provide findings and summary in response

## Response Format

### Success Response (200 OK)

```json
{
  "success": true,
  "message": "Security scan completed",
  "report_path": "/path/to/report.json",
  "findings": {
    "secrets": [...],
    "vulnerabilities": [...],
    "lint_issues": [...],
    "dependency_issues": [...]
  },
  "summary": {
    "total_secrets": 0,
    "total_vulnerabilities": 0,
    "total_lint_issues": 0,
    "total_dependency_issues": 0
  },
  "timestamp": "2024-01-15T10:00:00.000000"
}
```

### Error Response

```json
{
  "success": false,
  "error": "Error message",
  "timestamp": "2024-01-15T10:00:00.000000"
}
```

## Related Endpoints

- `GET /security-report` - Retrieve the latest security report
- `GET /security-summary` - Get a quick summary of security findings
- `GET /health` - Health check endpoint

## Examples

### Basic security scan

```bash
curl -X POST http://localhost:8080/security-scan
```

### Security scan with custom output directory

```bash
curl -X POST http://localhost:8080/security-scan \
  -H "Content-Type: application/json" \
  -d '{"output_dir": "/custom/path/security_reports"}'
```

### Retrieve latest report

```bash
curl http://localhost:8080/security-report
```

### Get security summary

```bash
curl http://localhost:8080/security-summary
```