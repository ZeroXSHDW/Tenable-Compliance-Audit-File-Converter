# Implementation Plan: Tenable Compliance Audit File Converter

## Overview

This implementation plan addresses the comprehensive enhancement of the Tenable Compliance Audit File Converter system to support multiple input/output formats, large file handling, compliance validation, security scanning, batch processing, and API/CLI interfaces. The plan builds upon the existing modular codebase with proven field detection, XLSX/HTML generation, and security scanning capabilities.

**Current State:**
- Test Coverage: 236+ tests passing (19 security tests)
- Security Rating: LOW risk (improvements pending)
- Code Quality: Good (comprehensive type hints, modular design)
- Existing Formats: JSON input/output, XLSX, HTML output
- Existing Features: Field detection, XLSX schema validation, security scanning

---

## 1. Requirements Analysis

### 1.1 Functional Requirements

| # | Requirement | Description |
|---|-------------|-------------|
| 1 | **Multiple Input Formats** | Support PDF, CSV, JSON, XML, and proprietary .audit formats |
| 2 | **Multiple Output Formats** | Generate PDF, CSV, JSON, HTML, Markdown, and SPDX SBOM outputs |
| 3 | **Large File Handling** | Streaming/chunking processing for files > 100MB |
| 4 | **Compliance Validation** | Validation for CIS, NIST, ISO 27001, PCI DSS, and custom standards |
| 5 | **Conversion Reports** | Detailed metrics: rows processed, errors, warnings, format compliance, duration |
| 6 | **Batch Processing** | Concurrent file processing with progress tracking and cancellation |
| 7 | **Security Scanning** | Malware detection, secrets scanning, code vulnerability analysis |
| 8 | **API Interface** | REST API with endpoints for conversion, status, and report retrieval |
| 9 | **CLI Interface** | Command-line tool with all features including config, dry-run, verbose |
| 10 | **80%+ Test Coverage** | Unit, integration, and E2E tests across all modules |

### 1.2 Non-Functional Requirements

- **Security-First**: All inputs validated, no hardcoded secrets, sandbox file processing
- **Performance**: Memory-efficient processing, graceful degradation on errors
- **Reliability**: Atomic file operations, comprehensive error handling, rollback capabilities
- **Maintainability**: Clear module boundaries, documented APIs, type hints throughout

### 1.3 Assumptions & Constraints

- Existing .audit format parser forms the basis for proprietary format support
- openpyxl available for XLSX generation (optional dependency)
- Python 3.9+ target environment
- Configuration-driven format selection via config.json

---

## 2. Architecture Review

### 2.1 Existing Architecture

The current codebase follows a modular pipeline architecture:

```
audit .audit files
    │
    ├──▶ data_extract_to_json.py → JSON extraction
    │           │
    │           ├──▶ extract_to_json() - parses blocks, filters fields, validates lengths
    │           │
    │           └──▶ validate_field_length() - length validation with MAX_FIELD_LENGTH/MAX_SHORT_FIELD_LENGTH
    │
    ├──▶ audit_parse_detector.py → Field detection & comparison
    │           │
    │           ├──▶ detect_audit_fields() - returns (all_keys, missing_keys, unexpected_keys)
    │           │
    │           └──▶ detect_missing_keys() - backward-compatible wrapper
    │
    ├──▶ field_detection.py → Reusable field detection
    │           │
    │           ├──▶ detect_fields() - detects fields in single file
    │           │
    │           └──▶ detect_all_fields() - aggregates fields across directory (portal_audits/flat)
    │
    ├──▶ audit_extract_helper.py → XLSX/HTML generation
    │           │
    │           ├──▶ write_xlsx() - openpyxl-based XLSX with formatting, schema validation
    │           │
    │           ├──▶ write_html() - HTML5 with CSS, table semantics, control char sanitization
    │           │
    │           ├──▶ process_file() - orchestrates JSON→XLSX/HTML pipeline
    │           │
    │           └──▶ validate_xlsx_schema() - post-generation header/formula/width validation
    │
    ├──▶ execute_all_scripts.py → Batch processing orchestrator
    │           │
    │           ├──▶ execute_all() - platform loop with field auto-detection
    │           │
    │           ├──▶ process_audit_file() - single file processing
    │           │
    │           ├──▶ compute_field_statistics() - field correctness metrics
    │           │
    │           ├──▶ compute_xlsx_statistics() - conversion timing metrics
    │           │
    │           └──▶ main() - CLI entry point with config resolution
    │
    ├──▶ audit_utils/__init__.py → Utility functions
    │           │
    │           ├──▶ detect_encoding() - chardet + utf-8 fallback
    │           │
    │           ├──▶ make_file_logger() - per-file file loggers
    │           │
    │           ├──▶ init_config() - config loading/creation
    │           │
    │           ├──▶ _default_config() - default configuration
    │           │
    │           ├──▶ get_config_checksum() - SHA256 verification
    │           │
    │           ├──▶ validate_json_file() - JSON integrity check
    │           │
    │           └──▶ sanitize_cell_value() - XLSX formula injection prevention
    │
    └──▶ security_scanner.py → Security scanning
            │
            ├──▶ scan_secrets() - regex-based secret detection
            │
            ├──▶ scan_code_for_vulnerabilities() - AST analysis (eval, exec, subprocess, pickle, YAML)
            │
            ├──▶ check_dependencies() - safety dependency scanning
            │
            ├──▶ check_hardcoded_secrets() - config.json secret detection
            │
            ├──▶ verify_no_secrets_in_git() - git history scanning
            │
            └──▶ run_all_scans() - comprehensive report generation
```

### 2.2 Proposed Architecture Enhancements

```mermaid
graph TD
    subgraph Input Layer
        A[CLI Interface] -->|Arguments| B[Config Resolver]
        C[REST API] -->|HTTP Requests| B
        B -->|Config JSON| D[Format Handlers]
    end

    subgraph Format Handlers
        D -->|Input: PDF| E[PDF Parser]
        D -->|Input: CSV| F[CSV Parser]
        D -->|Input: JSON| G[JSON Handler]
        D -->|Input: XML| H[XML Parser]
        D -->|Input: .audit| I[Audit Parser]
    end

    subgraph Processing Layer
        E -->|Streaming| J[Chunk Processor]
        F -->|Streaming| J
        G -->|Streaming| J
        H -->|Streaming| J
        I -->|Streaming| J
    end

    J -->|Validated Data| K[Compliance Validator]
    K -->|Validated Data| L[Format Converter]
    L -->|Output: PDF| M[PDF Generator]
    L -->|Output: CSV| N[CSV Generator]
    L -->|Output: JSON| O[JSON Preserver]
    L -->|Output: HTML| P[HTML Generator]
    L -->|Output: Markdown| Q[Markdown Generator]
    L -->|Output: SPDX| R[SPDX Generator]

    subgraph Security Layer
        K -->|Scanning| S[Security Scanner]
        S -->|Results| T[Risk Assessor]
    end

    subgraph Output Layer
        T -->|Report| U[Conversion Report]
        U -->|Metrics| V[Dashboard/CLI]
    end

    style CLI fill:#e3f2fd,stroke:#1976d2,stroke-width:2px
    style API fill:#e3f2fd,stroke:#1976d2,stroke-width:2px
    style PDF fill:#fff3e0,stroke:#f57c00,stroke-width:2px
    style CSV fill:#fff3e0,stroke:#f57c00,stroke-width:2px
    style JSON fill:#fff3e0,stroke:#f57c00,stroke-width:2px
    style HTML fill:#fff3e0,stroke:#f57c00,stroke-width:2px
    style Markdown fill:#fff3e0,stroke:#f57c00,stroke-width:2px
    style SPDX fill:#fff3e0,stroke:#f57c00,stroke-width:2px
    style Security fill:#ffebee,stroke:#c62828,stroke-width:2px
    style Processing fill:#e8f5e9,stroke:#388e3c,stroke-width:2px
```

### 2.3 Key Design Principles

1. **Modular Format Handlers**: Each input/output format is a separate plugin module
2. **Streaming Processing**: Chunk-based processing for memory efficiency
3. **Configuration-Driven**: Format selection, compliance standards, and security settings via config
4. **Security Sandbox**: Isolated file processing with content sanitization
5. **Observable Pipeline**: Progress callbacks, error events, completion hooks

---

## 3. Implementation Phases

### Phase 1: Foundation & Input Format Support (Weeks 1-3)

#### 3.1 PDF Parser Module
**Files to create:** `converters/pdf_parser.py`
**Files to modify:** None (new module)

**Deliverables:**
- PDF text extraction using `PyPDF2` or `pdfminer.six`
- Handle multi-page .audit-like PDFs
- Extract tables and structured data
- Fallback for scanned PDFs (metadata only)

**Key Functions:**
```python
def extract_text_from_pdf(pdf_path: str, logger) -> str:
    """Extract text content from PDF file."""

def extract_tables_from_pdf(pdf_path: str, logger) -> list[dict]:
    """Extract table structures from PDF."""
```

**Dependencies:** PyPDF2>=3.0.0 OR pdfminer.sax

**Risks:** PDF parsing variability, encrypted PDFs, large file sizes

#### 3.2 CSV Parser Module
**Files to create:** `converters/csv_parser.py`
**Files to modify:** None (new module)

**Deliverables:**
- CSV dialect detection
- Header-based field mapping
- Support for quoted values with embedded commas
- Empty row handling

**Key Functions:**
```python
def parse_csv(file_path: str, config_fields: list[str] | None = None, logger) -> tuple[list[str], list[dict]]:
    """Parse CSV file returning (fields, items)."""
```

**Dependencies:** Built-in `csv` module

**Risks:** Delimiter detection, encoding issues, missing headers

#### 3.3 XML Parser Module
**Files to create:** `converters/xml_parser.py`
**Files to modify:** None (new module)

**Deliverables:**
- XML namespace handling
- Element-to-field mapping
- Attribute extraction
- Graceful handling of malformed XML

**Key Functions:**
```python
def parse_xml(file_path: str, tag_mapping: dict[str, str] | None = None, logger) -> tuple[list[str], list[dict]]:
    """Parse XML file returning (fields, items)."""
```

**Dependencies:** Built-in `xml.etree.ElementTree`

**Risks:** Namespace complexity, deep nesting, circular references

#### 3.4 Enhanced Audit Parser
**Files to modify:** `audit_parse_detector.py`, `field_detection.py`
**Files to create:** None (enhance existing)

**Deliverables:**
- Support for proprietary .audit format variants
- Improved error handling for corrupt files
- Caching of detected fields for performance

**Key Enhancements:**
- Add `detect_audit_format()` to auto-detect format variant
- Add `parse_audit_variant()` for format-specific parsing

---

### Phase 2: Output Format Generation (Weeks 4-6)

#### 4.1 CSV Generator
**Files to create:** `converters/csv_generator.py`
**Files to modify:** None (new module)

**Deliverables:**
- Configurable delimiter and quoting
- Header customization
- Chunked writing for large datasets
- UTF-8 BOM handling

**Key Functions:**
```python
def generate_csv(items: list[dict], fields: list[str], output_path: str, config: dict, logger) -> None:
    """Generate CSV output from items."""
```

**Dependencies:** Built-in `csv` module

#### 4.2 Markdown Generator
**Files to create:** `converters/markdown_generator.py`
**Files to modify:** None (new module)

**Deliverables:**
- GitHub-flavored markdown tables
- Code block formatting for values
- Table of contents generation
- Front matter support

**Key Functions:**
```python
def generate_markdown(items: list[dict], fields: list[str], output_path: str, config: dict, logger) -> None:
    """Generate markdown output from items."""
```

**Dependencies:** Built-in Python

#### 4.3 SPDX SBOM Generator
**Files to create:** `converters/spdx_generator.py`
**Files to modify:** None (new module)

**Deliverables:**
- Software Bill of Materials generation
- Package name, version, and licensing info
- Dependencies graph
- CycloneDX compatible output

**Key Functions:**
```python
def generate_spdx(items: list[dict], output_path: str, config: dict, logger) -> None:
    """Generate SPDX SBOM output from items."""
```

**Dependencies:** Optional `spdx-tools` package

#### 4.4 PDF Generator (Report)
**Files to create:** `converters/pdf_report_generator.py`
**Files to modify:** None (new module)

**Deliverables:**
- Professional report generation with styling
- Table formatting matching XLSX/HTML
- Page numbering and headers
- Embedded images/logos

**Key Functions:**
```python
def generate_pdf_report(items: list[dict], fields: list[str], output_path: str, config: dict, logger) -> None:
    """Generate PDF report from items."""
```

**Dependencies:** ReportLab or WeasyPrint

---

### Phase 3: Compliance Validation (Weeks 7-9)

#### 5.1 Compliance Validator Module
**Files to create:** `validation/compliance_validator.py`
**Files to modify:** None (new module)

**Deliverables:**
- Compliance standard selection (CIS, NIST, ISO 27001, PCI DSS)
- Field-level validation rules per standard
- Return compliance score and findings

**Supported Standards:**
- **CIS Controls**: Basic, Intermediate, Advanced subsets
- **NIST 800-53**: Families (AC, AU, CM, etc.)
- **ISO 27001**: Annex A controls
- **PCI DSS**: Requirements 2-11

**Key Functions:**
```python
class ComplianceValidator:
    def validate(items: list[dict], standard: str, config_fields: list[str]) -> dict:
        """Validate items against compliance standard.
        
        Returns:
            {
                "compliant": bool,
                "score": float (0-100),
                "findings": [
                    {
                        "severity": "critical|high|medium|low",
                        "control": "control_id",
                        "message": "description",
                        "suggestion": "remediation"
                    }
                ],
                "missing_fields": [str],
                "extra_fields": [str]
            }
        """
```

**Validation Rules Examples:**
- **NIST 800-53 AU-2**: Ensure `action_logging` field present and non-empty
- **PCI DSS 2**: Ensure `card_data_handling` field present
- **ISO 27001 A.8.1**: Ensure `access_control_policy` field present

**Dependencies:** None (rule-based)

**Risks:** Rule maintenance, standard version differences, false positives/negatives

#### 5.2 Compliance Report Integration
**Files to modify:** `audit_extract_helper.py`, `execute_all_scripts.py`
**Files to create:** None (integrate existing)

**Deliverables:**
- Attach compliance validation results to conversion reports
- Generate compliance summary metrics
- Flag non-compliant items for review

---

### Phase 4: Large File & Batch Processing (Weeks 10-12)

#### 6.1 Streaming Chunk Processor
**Files to create:** `processing/chunk_processor.py`
**Files to modify:** None (new module)

**Deliverables:**
- Configurable chunk size (default: 1000 items per chunk)
- Progress callback interface
- Memory-efficient processing
- Cancel/resume support

**Key Functions:**
```python
class ChunkProcessor:
    def __init__(self, chunk_size: int = 1000, progress_callback: callable | None = None, logger: logging.Logger | None = None):
        """Initialize chunk processor."""
    
    def process(self, items: list[dict], processor_func: callable) -> list[Any]:
        """Process items in chunks, calling processor_func(chunk) for each."""
    
    def set_progress(self, current: int, total: int, message: str = "") -> None:
        """Update progress state."""
```

**Risks:** Chunk size tuning, memory fragmentation, partial failure handling

#### 6.2 Batch Processing Orchestrator
**Files to modify:** `execute_all_scripts.py`
**Files to create:** `processing/batch_orchestrator.py` (optional)

**Deliverables:**
- Concurrent platform processing
- Progress tracking (files completed, items processed, errors)
- Cancellation support
- Per-platform statistics aggregation

**Key Enhancements to `execute_all()`:**
- Add `--max-concurrent` CLI flag
- Add progress callback support
- Add cancellation handling
- Add per-platform timing metrics

**Current `execute_all()` signature enhancement:**
```python
def execute_all(
    audit_dir: str,
    output_dir: str,
    config: dict,
    logger: logging.Logger,
    field_logger: logging.Logger,
    verbose: bool,
    dry_run: bool = False,
    config_path: str | None = None,
    max_concurrent: int | None = None,  # NEW
    progress_callback: callable | None = None,  # NEW
) -> None:
```

#### 6.3 Progress Reporting Interface
**Files to modify:** `execute_all_scripts.py`, CLI handlers
**Files to create:** None (integrate)

**Deliverables:**
- Console progress display
- JSON progress output for API
- Log file progress entries
- Percentage complete estimation

---

### Phase 5: API & CLI Interface (Weeks 13-15)

#### 7.1 REST API Framework
**Files to create:** `api/app.py`, `api/routes.py`
**Files to modify:** None (new module)

**Deliverables:**
- FastAPI-based REST API
- Conversion endpoints:
  - `POST /convert` - submit conversion job
  - `GET /status/{job_id}` - check job status
  - `GET /report/{job_id}` - retrieve conversion report
  - `GET /health` - health check
- Job queue system (in-memory or Redis)
- Authentication middleware (API keys)

**API Endpoints:**

| Endpoint | Method | Request | Response |
|----------|--------|---------|----------|
| `/convert` | `POST` | `{ "input_format", "output_format", "file_url", "config" }` | `{ "job_id", "status", "message" }` |
| `/status/{job_id}` | `GET` | - | `{ "status", "progress", "message", "estimated_completion" }` |
| `/report/{job_id}` | `GET` | - | `{ "metrics", "findings", "output_files", "compliance" }` |
| `/health` | `GET` | - | `{ "status", "dependencies", "version" }` |

**Dependencies:** FastAPI, uvicorn, python-multipart

**Risks:** API versioning, request size limits, concurrent job limits

#### 7.2 CLI Enhancements
**Files to modify:** `execute_all_scripts.py`, `main.py` (if exists)
**Files to create:** None (enhance existing)

**Deliverables:**
- All conversion formats via CLI flags
- Config file generation and editing
- Batch mode with progress display
- Dry-run mode for all formats

**New CLI Flags:**
```
--input-format    Input format (pdf, csv, json, xml, audit) [default: audit]
--output-format   Output format(s) (csv, json, html, markdown, pdf, spdx) [default: xlsx,html]
--chunk-size      Items per chunk for large files [default: 1000]
--max-concurrent  Max concurrent platform processes [default: 4]
--compliance      Compliance standard to validate against (cis, nist, iso27001, pci-dss)
--scan-security   Enable security scanning [default: true]
--progress        Show progress bar [default: true]
--verbose         DEBUG logging level
--config          Path to config file
--dry-run         Preview without generating output files
```

---

### Phase 6: Security Integration (Weeks 16-18)

#### 8.1 File Security Scanning
**Files to modify:** `security_scanner.py`, `processing/chunk_processor.py`
**Files to create:** `security/file_scanner.py` (optional)

**Deliverables:**
- Malware detection using virus signatures or heuristic analysis
- Secrets scanning in converted files
- Code vulnerability scanning in extracted data
- Sandbox file processing with timeout

**Integration with Chunk Processor:**
```python
class SecureChunkProcessor(ChunkProcessor):
    def process(self, items: list[dict], processor_func: callable) -> list[Any]:
        # Step 1: Scan each item for secrets/vulnerabilities
        # Step 2: Sanitize items if needed
        # Step 3: Call original processor_func
        # Step 4: Generate security warnings if issues found
```

#### 8.2 Security Configuration
**Files to create:** `config/security.json` (or extend config.json)
**Files to modify:** None

**Deliverables:**
- Scan timeout settings
- Pattern libraries for secret detection
- Exclusion lists for false positives
- Report severity thresholds

**Sample Security Config:**
```json
{
    "scan_timeout_seconds": 30,
    "secret_patterns": {
        "api_key": {"min_length": 16, "prefix_pattern": "(?i)(api[_-]?key)"},
        "password": {"min_length": 8, "prefix_pattern": "(?i)(password|pwd)"},
        "token": {"min_length": 16, "prefix_pattern": "(?i)(token|bearer)"}
    },
    "exclude_patterns": ["test_", "placeholder", "example"],
    "severity_threshold": "medium"
}
```

---

### Phase 7: Testing & Quality Assurance (Weeks 19-22)

#### 9.1 Test Strategy

**Test Pyramid:**
```
           E2E Tests (10%)
              │
  Integration Tests (20%) │
              │
  Unit Tests (70%) ──────┘
```

**Unit Tests (80%+ coverage target):**
- Individual format parsers (PDF, CSV, XML)
- Field detection and validation functions
- XLSX/HTML generation
- Compliance validation rules
- Security scanner functions
- Chunk processor logic

**Integration Tests:**
- End-to-end conversion pipelines
- Batch processing with multiple platforms
- API request/response cycles
- Compliance validation integration

**E2E Tests:**
- Full conversion workflows
- Large file handling (>50MB)
- Security scanning integration
- API endpoint testing

**Test Data fixtures:**
- `tests/fixtures/` - existing tiny.audit, various test files
- `tests/fixtures/pdf/` - sample PDF files for parser testing
- `tests/fixtures/csv/` - sample CSV files
- `tests/fixtures/xml/` - sample XML files

#### 9.2 Test Files to Create

| File | Purpose |
|------|---------|
| `tests/test_pdf_parser.py` | PDF text/table extraction tests |
| `tests/test_csv_parser.py` | CSV parsing tests |
| `tests/test_xml_parser.py` | XML parsing tests |
| `tests/test_compliance_validator.py` | Compliance validation tests |
| `tests/test_chunk_processor.py` | Chunk processing tests |
| `tests/test_batch_orchestrator.py` | Batch processing tests |
| `tests/test_api_integration.py` | API integration tests |
| `tests/test_security_scanner_ext.py` | Extended security tests |

**Sample Test Structure:**
```python
class TestPDFParser(unittest.TestCase):
    def setUp(self):
        self.logger = logging.getLogger("test_pdf")
        self.logger.addHandler(logging.NullHandler())
    
    def test_extract_text_basic(self):
        """Test basic text extraction from PDF."""
        from converters.pdf_parser import extract_text_from_pdf
        with tempfile.TemporaryDirectory() as tmp:
            pdf_path = Path(tmp) / "test.pdf"
            # Create minimal PDF with known content
            pdf_path.write_bytes(create_test_pdf("Hello World, Type: TEST"))
            result = extract_text_from_pdf(str(pdf_path), self.logger)
            self.assertIn("Hello", result)
            self.assertIn("TYPE", result)
    
    def test_extract_tables(self):
        """Test table extraction from PDF."""
        from converters.pdf_parser import extract_tables_from_pdf
        with tempfile.TemporaryDirectory() as tmp:
            pdf_path = Path(tmp) / "test_with_table.pdf"
            # Create PDF with table
            pdf_path.write_bytes(create_test_pdf_with_table())
            tables = extract_tables_from_pdf(str(pdf_path), self.logger)
            self.assertGreater(len(tables), 0)
            self.assertIn("description", tables[0])
```

#### 9.3 Ruff/Linting Standards
- All new modules must pass `ruff check --select=E,F,W`
- Type hints required for all public functions
- Docstrings for all public functions (numpy style)
- Maximum 100 lines per function, 400 lines per module

#### 9.4 Coverage Requirements
- Minimum 80% overall coverage
- Minimum 70% per module
- Critical paths must have 95%+ coverage
- New code must not decrease existing coverage

#### 9.5 Continuous Integration

**GitHub Actions Workflow** (`.github/workflows/ci.yml`):
```yaml
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main, develop]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: pip install -e .
      - run: pip install pytest ruff mypy
      - run: ruff check .
      - run: pytest tests/ --cov=./ --cov-report=xml
      - run: mypy --strict ./
  
  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install safety
      - run: safety check --full-report
  
  build:
    runs-on: ubuntu-latest
    needs: test
    steps:
      - uses: actions/checkout@v4
      - run: pip install build
      - run: python -m build
```

---

## 5. Security Considerations

### 5.1 Security-First Design Principles

1. **Input Validation**: All file paths, formats, and config values validated at system boundaries
2. **Sandboxed Processing**: File processing occurs in isolated environment with timeouts
3. **No Hardcoded Secrets**: All secrets from environment variables or secure secret manager
4. **Principle of Least Privilege**: Processing workers have minimal required permissions
5. **Defense in Depth**: Multiple layers of validation and sanitization

### 5.2 Threat Model

| Threat | Impact | Mitigation |
|--------|--------|------------|
| Malicious PDF/CSV/XML | Code execution, data exfiltration | Content sanitization, format validation, size limits |
| Hardcoded Secrets in Config | Credential leakage | Environment variable validation, config encryption, secret scanning |
| Formula Injection in XLSX | Spreadsheet compromise | `sanitize_cell_value()` apostrophe prefix, value type enforcement |
| Path Traversal | File system access | Path resolution with `os.path.realpath()`, directory confinement |
| Memory Exhaustion | Denial of service | Chunk processing, size limits, timeout enforcement |
| Unauthorized API Access | Data exposure | API authentication, rate limiting, request validation |

### 5.3 Security Implementation Details

#### 5.3.1 File Size Limits
```python
# Maximum file size for processing (configurable)
MAX_FILE_SIZE = 500 * 1024 * 1024  # 500MB default
MAX_CHUNK_SIZE = 1000  # Items per chunk

# In processing pipeline
def validate_file_size(file_path: str, max_size: int = MAX_FILE_SIZE, logger) -> bool:
    file_size = os.path.getsize(file_path)
    if file_size > max_size:
        logger.warning(f"File {file_path} exceeds size limit of {max_size // (1024*1024)}MB")
        return False
    return True
```

#### 5.3.2 Content Sanitization
```python
# Sanitize all extracted values before output
def sanitize_output_value(value: Any, output_format: str) -> Any:
    """Sanitize value for safe output in specified format."""
    if isinstance(value, str):
        # Remove control characters
        value = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', value)
        # Prevent XSS in HTML
        if output_format == "html":
            value = escape(value)
        # Prevent formula injection in XLSX
        if output_format == "xlsx":
            if value.startswith("="):
                value = "'" + value
    return value
```

#### 5.3.3 API Security
```python
# Rate limiting middleware (FastAPI example)
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key=get_remote_address)

app = FastAPI()
app.state.limiter = limiter
# Apply to all routes
app.middleware("http")(limiter.limit("200 per minute"))
```

#### 5.3.4 Authentication
```python
# API key authentication dependency
async def get_api_key(
    api_key: str = Header(...),
    db: Session = Depends(get_db)
):
    """Validate API key from header."""
    user = db.query(User).filter(User.api_key == api_key).first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return user
```

### 5.4 Dependency Security

**Regular Security Scans:**
- `safety check --full-report` for known vulnerabilities
- `pip-audit` for transitive dependency risks
- Manual review of critical dependency updates

**Dependency Allowlist:**
```python
# Critical dependencies with pinned versions
DEPENDENCIES = {
    "pyyaml": ">=6.0,<7.0",
    "openpyxl": ">=3.1.0,<4.0.0",
    "PyPDF2": ">=3.0.0,<4.0.0",
    "fastapi": ">=0.100.0,<0.110.0",
    "fastapi.security": ">=0.100.0,<0.110.0",
}
```

---

## 6. Implementation Timeline

### Phase 1: Foundation & Input Format Support (Weeks 1-3)
**Weeks 1-2:** PDF parser module, CSV parser module, XML parser module
**Weeks 2-3:** Enhanced audit parser with format detection

**Deliverables:**
- `converters/pdf_parser.py` - PDF text/table extraction
- `converters/csv_parser.py` - CSV parsing with field mapping
- `converters/xml_parser.py` - XML element-to-field mapping
- Enhanced `audit_parse_detector.py` - Format auto-detection

**Risks Mitigated:**
- PDF parsing variability → Multiple parser fallbacks
- CSV delimiter detection → Sniffing + config override
- XML namespace complexity → Configurable tag mapping

### Phase 2: Output Format Generation (Weeks 4-6)
**Weeks 4-5:** CSV generator, Markdown generator, SPDX generator
**Weeks 5-6:** PDF report generator

**Deliverables:**
- `converters/csv_generator.py` - CSV output generation
- `converters/markdown_generator.py` - Markdown table generation
- `converters/spdx_generator.py` - SPDX SBOM generation
- `converters/pdf_report_generator.py` - Professional PDF reports

**Risks Mitigated:**
- UTF-8 handling → Explicit encoding declarations
- Large dataset memory → Chunked writing support
- Table formatting consistency → Shared style utilities

### Phase 3: Compliance Validation (Weeks 7-9)
**Weeks 7-8:** Compliance validator module with CIS/NIST/ISO/PCI rules
**Weeks 8-9:** Integration with conversion pipeline and report generation

**Deliverables:**
- `validation/compliance_validator.py` - Multi-standard compliance validation
- Integration with `execute_all_scripts.py` and `audit_extract_helper.py`

**Risks Mitigated:**
- Rule maintenance → External configuration + versioned rules
- Standard interpretation → Clear test cases per control
- False positives/negatives → Configurable severity thresholds

### Phase 4: Large File & Batch Processing (Weeks 10-12)
**Weeks 10-11:** Chunk processor with progress tracking
**Weeks 11-12:** Batch orchestrator with concurrent processing

**Deliverables:**
- `processing/chunk_processor.py` - Streaming chunk processing
- Enhanced `execute_all_scripts.py` - Concurrent platform processing
- Progress callback interface and CLI progress display

**Risks Mitigated:**
- Memory exhaustion → Configurable chunk sizes + memory monitoring
- Partial failures → Per-chunk error handling + continue-on-error option
- Progress tracking → Unified callback interface + console display

### Phase 5: API & CLI Interface (Weeks 13-15)
**Weeks 13-14:** REST API with FastAPI (job queue, endpoints)
**Weeks 14-15:** CLI enhancements with all new flags

**Deliverables:**
- `api/app.py` - FastAPI application with conversion endpoints
- `api/routes.py` - Route definitions and handlers
- CLI flag updates in `execute_all_scripts.py`

**Risks Mitigated:**
- API versioning → Semantic versioning + deprecation policy
- Request size limits → Configurable max file size + streaming uploads
- Concurrent job limits → Job queue with max concurrent jobs setting

### Phase 6: Security Integration (Weeks 16-18)
**Weeks 16-17:** File security scanning integration
**Weeks 17-18:** Security configuration and sandboxing

**Deliverables:**
- Security scanning integration in chunk processor
- `config/security.json` - Security scan configuration
- Sandboxed file processing with timeout enforcement

**Risks Mitigated:**
- Malicious content → Multi-layer scanning + sandbox isolation
- Secret leakage → Pre-commit scanning + config validation
- Denial of service → Timeouts + size limits + resource monitoring

### Phase 7: Testing & Quality Assurance (Weeks 19-22)
**Weeks 19-21:** Unit, integration, and E2E test development
**Weeks 21-22:** Coverage analysis, linting, type checking

**Deliverables:**
- 80%+ test coverage across all modules
- Passing `ruff check` and `mypy --strict`
- Comprehensive test suite in `tests/` directory

**Risks Mitigated:**
- Coverage gaps → Targeted test development per module
- Regression risks → CI pipeline with full test suite
- Type errors → Strict mypy checking + pre-commit hooks

### Phase 8: Documentation & Deployment (Weeks 23-24)
**Weeks 23-24:** Documentation, changelog, release preparation

**Deliverables:**
- Updated `README.md` with new features
- `CHANGELOG.md` with v2.5.0 release notes
- `docs/` directory with architecture, API, and user guides
- Version bump: `2.5.0`
- Git tag: `v2.5.0`
- npm/npmjs publish if applicable

**Risks Mitigated:**
- Documentation drift → Documentation as code + CI validation
- Release delays → Pre-planned timeline with buffers
- Publishing issues → Pre-release testing in isolated environment

---

## 7. Risks & Mitigations Summary

| Risk | Phase | Probability | Impact | Mitigation |
|------|-------|-------------|--------|------------|
| PDF parsing complexity | 1 | High | Medium | Multiple fallbacks, config-driven rules |
| Memory exhaustion on large files | 4 | Medium | High | Chunk processing, size limits, monitoring |
| Compliance rule accuracy | 3 | Medium | High | Configurable rules, user validation, version tracking |
| API rate limiting abuses | 5 | Low | Medium | Rate limiting + authentication + throttling |
| Security scanner false positives | 6 | Medium | Medium | Configurable thresholds + user override |
| Test coverage regression | 7 | Medium | High | Pre-commit hooks + CI gate + coverage reports |
| Dependency conflicts | All | Medium | Medium | Version pinning + compatibility matrix |
| Cross-format data loss | 1-2 | Low | Medium | Validation at each pipeline stage + integrity checks |

---

## 8. Success Criteria

### 8.1 Functional Completeness
- [ ] Support for all 5 input formats (PDF, CSV, JSON, XML, .audit)
- [ ] Support for all 6 output formats (CSV, JSON, HTML, Markdown, PDF, SPDX)
- [ ] Batch processing with progress tracking for 10+ concurrent files
- [ ] Compliance validation for 4 standards (CIS, NIST, ISO, PCI DSS)
- [ ] Security scanning integration with configurable rules
- [ ] REST API with all endpoints functional
- [ ] CLI with all new flags working

### 8.2 Quality Metrics
- [ ] 80%+ test coverage across all modules
- [ ] `ruff check` passes with 0 errors
- [ ] `mypy --strict` passes with 0 errors
- [ ] All new code follows project type hint conventions
- [ ] Documentation complete and up-to-date

### 8.3 Performance Requirements
- [ ] Processing speed: < 30 seconds for 1000-item batch
- [ ] Memory usage: < 500MB for 10,000-item batch with chunking
- [ ] API response time: < 2 seconds for status check
- [ ] Large file handling: Up to 500MB without timeout

### 8.4 Security Requirements
- [ ] No hardcoded secrets in source code
- [ ] All file inputs validated and sanitized
- [ ] Security scanning runs by default
- [ ] Configurable security thresholds
- [ ] No XSS vulnerabilities in HTML output (validated)
- [ ] No formula injection in XLSX output (validated)

### 8.5 Timeline
- [ ] Phase 1-2 complete by end of Week 3
- [ ] Phase 3-4 complete by end of Week 6
- [ ] Phase 5-6 complete by end of Week 9
- [ ] Phase 7-8 complete by end of Week 12
- [ ] Full release v2.5.0 by end of Week 24

---

## 9. Files Created/Modified Summary

### New Files (Est. 25+)
```
converters/
├── pdf_parser.py          # PDF text/table extraction
├── csv_parser.py          # CSV parsing with field mapping
├── xml_parser.py          # XML element-to-field mapping
├── csv_generator.py       # CSV output generation
├── markdown_generator.py  # Markdown table generation
├── spdx_generator.py      # SPDX SBOM generation
└── pdf_report_generator.py # Professional PDF reports

validation/
└── compliance_validator.py # Multi-standard compliance validation

processing/
├── chunk_processor.py     # Streaming chunk processing
└── batch_orchestrator.py  # Concurrent batch processing

api/
├── app.py                # FastAPI application
└── routes.py             # Route definitions and handlers

config/
└── security.json          # Security scan configuration

docs/
├── implementation_plan.md # This plan
├── api_reference.md       # API documentation
└── user_guide.md         # User documentation

tests/
├── test_pdf_parser.py     # PDF parser tests
├── test_csv_parser.py     # CSV parser tests
├── test_xml_parser.py     # XML parser tests
├── test_compliance_validator.py # Compliance validation tests
├── test_chunk_processor.py # Chunk processor tests
├── test_batch_orchestrator.py # Batch processor tests
├── test_api_integration.py # API integration tests
└── test_security_scanner_ext.py # Extended security tests
```

### Modified Files (Est. 15)
```
audit_parse_detector.py   # Format auto-detection enhancement
field_detection.py        # Format variant parsing
data_extract_to_json.py   # Field length validation enhancement
audit_extract_helper.py   # Compliance report integration, CLI flag support
execute_all_scripts.py    # Concurrent processing, CLI flags, progress tracking
security_scanner.py       # Integration with chunk processor
config.json               # New flags and standards selection
CHANGELOG.md              # Release notes
README.md                 # Updated feature list
```

### Test Files (Est. 12)
See Section 4.2 test files list.

---
*Plan generated on Wed Dec 09 2026 for the Tenable Compliance Audit File Converter project.*
*Implementation spans 24 weeks with parallelizable phases for efficient delivery.*
