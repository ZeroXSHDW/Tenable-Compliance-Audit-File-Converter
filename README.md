# Tenable Compliance Audit File Converter

![Version](https://img.shields.io/badge/version-2.4.0-blue)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Tests](https://img.shields.io/badge/tests-312%20passed-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)

Automated pipeline for converting Tenable Compliance Audit files (.audit) to structured JSON, XLSX, and HTML formats. Includes a security scanning HTTP API server.

## Features

- **Audit File Parsing** — Extract structured data from `.audit` files (supports `custom_item`, `item`, `variable` blocks)
- **Multi-Format Output** — JSON, XLSX (Excel), and HTML with professional styling
- **Field Detection** — Automatic field discovery across platforms and audit files
- **Field Length Validation** — Configurable limits (256 default, 64 for sensitive fields)
- **XLSX Schema Validation** — Header verification, formula injection prevention, column width validation
- **HTML5 Output** — Responsive tables with UTF-8 support, CSS styling, zebra striping
- **Dual Layout Support** — `portal_audits/<platform>/` and flat `<platform>/` directory structures
- **Security Scanner** — Secret detection, vulnerability scanning, dependency checking
- **HTTP API Server** — REST endpoints for security scanning and reporting
- **Dry-Run Mode** — Preview processing without generating output files
- **Config-Driven** — All behavior controlled via `config.json`

## Architecture

```
.audit files  →  data_extract_to_json.py  →  JSON  →  audit_extract_helper.py  →  XLSX + HTML
                     │                                                     │
                     └────────────────── execute_all_scripts.py ───────────┘
                                                  │
                                    ┌─────────────┴─────────────┐
                                    ▼                           ▼
                              field_detection.py           security_scanner.py
```

## Quick Start

### Prerequisites
- Python 3.11+
- `pip install -e .` (installs dependencies from pyproject.toml)

### Run Full Pipeline
```bash
# Place .audit files in "audit files/<platform>/" or "audit files/portal_audits/<platform>/"
python execute_all_scripts.py "audit files" "output files"
```

### Run with Dry-Run (Preview)
```bash
python execute_all_scripts.py "audit files" "output files" --dry-run
```

### Start HTTP API Server
```bash
python server.py --host 0.0.0.0 --port 8080
# Endpoints: GET /, GET /health, POST /security-scan, GET /security-report, GET /security-summary
```

### Run Security Scanner CLI
```bash
python security_scanner.py --output-dir debug/security_reports
```

### Run Full Verification (Tests + Coverage + Lint + Types + Security)
```bash
python verify.py --full
```

## Configuration

Edit `config.json` to customize behavior:

```json
{
    "directories": {
        "audit_dir": "audit files",
        "output_dir": "output files",
        "debug_dir": "debug",
        "config_file": "config.json"
    },
    "preprocessing": {
        "key_fields": ["description", "type", "cmd", "value", "..."]
    },
    "logging": {
        "level": "INFO",
        "format": "%(asctime)s - %(levelname)s - %(message)s"
    },
    "output": {
        "output_format": ["xlsx", "html"]
    }
}
```

### Config Options
| Option | Description |
|--------|-------------|
| `directories.audit_dir` | Input directory for audit files |
| `directories.output_dir` | Output directory for JSON/XLSX/HTML |
| `directories.debug_dir` | Debug logs directory |
| `preprocessing.key_fields` | Required fields to track across platforms |
| `logging.level` | Log level (DEBUG, INFO, WARNING, ERROR) |
| `output.output_format` | Output formats: `["xlsx", "html"]` |

## CLI Options

```bash
python execute_all_scripts.py --help

Usage:
  execute_all_scripts.py AUDIT_DIR OUTPUT_DIR [options]

Options:
  --config PATH       Path to config.json (default: ./config.json or $CONFIG_FILE)
  --verbose           Enable DEBUG logging
  --dry-run           Preview processing without generating XLSX/HTML
```

Environment variable: `CONFIG_FILE=/path/to/config.json`

## Output Structure

```
output files/
├── json/
│   └── <platform>/
│       └── extracted_data_<filename>.json
├── xlsx/
│   └── <platform>/
│       └── extracted_<filename>.xlsx
└── html/
    └── <platform>/
        └── extracted_<filename>.html
```

## Security Features

The security scanner detects:
- **Secrets**: API keys, passwords, tokens, private keys, AWS credentials
- **Code Vulnerabilities**: `eval()`, `exec()`, `subprocess shell=True`, `pickle`, unsafe YAML loading
- **Dependency Issues**: Known vulnerabilities via `safety`/`pip-audit`
- **Config Secrets**: Hardcoded credentials in `config.json`
- **Git History**: Secrets committed in recent history

## Testing

```bash
# Run all tests
python -m pytest tests/ -v

# Run with coverage
python -m pytest tests/ --cov=. --cov-report=term-missing

# Run specific test module
python -m pytest tests/test_data_extract_to_json.py -v
```

## Code Quality

```bash
# Linting
python -m ruff check .

# Type checking
python -m mypy .

# Full verification (tests, coverage, lint, types, security)
python verify.py --full
```

## Project Structure

```
Tenable-Compliance-Audit-File-Converter/
├── server.py                    # HTTP API server
├── security_scanner.py          # Security scanning engine
├── security_config.py           # Security configuration
├── data_extract_to_json.py      # .audit → JSON extraction
├── audit_extract_helper.py      # JSON → XLSX/HTML conversion
├── audit_parse_detector.py      # Field detection in audit files
├── field_detection.py           # Multi-file field detection
├── execute_all_scripts.py       # Pipeline orchestration
├── generate_status_log.py       # Status log generation
├── verify.py                    # Verification script
├── config.json                  # Main configuration
├── pyproject.toml               # Tool configuration
├── audit_utils/                 # Shared utilities
├── tests/                       # 312 unit tests
├── commands/                    # Agent commands
├── skills/                      # Agent skills
├── debug/                       # Debug logs & reports
├── output files/                # Generated outputs
└── audit files/                 # Input audit files (user-provided)
```

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 2.4.0 | 2026-12-09 | Centralized audit_utils, dead code removal, improved encoding detection |
| 2.3.2 | 2026-12-08 | Logging level fixes, file logger centralization |
| 2.3.1 | 2026-12-07 | XLSX output_format fix, UTF-8 charset in HTML |
| 2.3.0 | 2026-12-06 | PEP 585 type hints, BOM stripping, filename handling |
| 2.2.0 | 2026-12-05 | Type hints, test coverage, field validation, XLSX/HTML improvements |

## License

MIT License — see [LICENSE](LICENSE) for details.

---

*Built with Python 3.11+ • Tested with 312 unit tests • ZeroDevLLC*