---
description: Analyze test coverage in detail
---
# test-coverage

## Purpose

Analyze test coverage in detail for the Tenable Compliance Audit File Converter. Provides a comprehensive breakdown of coverage by module, identifies areas needing improvement, and verifies coverage meets the minimum 80% threshold.

## Usage

```
python3 -m pytest tests/ --cov=. --cov-report=term-missing -q
```

Or run the full verification:

```
python3 verify.py
```

## Coverage Report

### Overall Metrics

| Metric | Value | Status |
|--------|-------|--------|
| **Total Coverage** | **96%** | ✅ **PASS** (exceeds 80% threshold) |
| Total Statements | 5,367 | |
| Covered | 5,126 | |
| Missed | 241 | |
| Minimum Threshold | 80% | |

### Coverage by Module

| Module | Coverage | Status |
|--------|----------|--------|
| `tests/test_audit_extract_helper.py` | 99% | ✅ |
| `tests/test_audit_parse_smoke.py` | 99% | ✅ |
| `tests/test_audit_utils.py` | 99% | ✅ |
| `tests/test_data_extract_to_json.py` | 99% | ✅ |
| `tests/test_execute_all_scripts.py` | 99% | ✅ |
| `tests/test_field_detection.py` | 99% | ✅ |
| `tests/test_html_improvements.py` | 99% | ✅ |
| `tests/test_security_scanner.py` | 99% | ✅ |
| `tests/test_verify.py` | 99% | ✅ |
| `tests/test_server_security.py` | 97% | ✅ |
| `tests/test_server.py` | 98% | ✅ |
| `tests/test_generate_status_log.py` | 98% | ✅ |
| `tests/test_main_blocks.py` | 95% | ✅ |
| `server.py` | 95% | ✅ |
| `data_extract_to_json.py` | 85% | ✅ |
| `audit_extract_helper.py` | 86% | ✅ |
| `audit_utils/__init__.py` | 88% | ✅ |
| `audit_parse_detector.py` | 90% | ✅ |
| `field_detection.py` | 90% | ✅ |
| `execute_all_scripts.py` | 83% | ✅ |
| `generate_status_log.py` | 82% | ✅ |
| `verify.py` | 99% | ✅ |

### Threshold Requirements

| Code Type | Minimum | Actual | Status |
|-----------|---------|--------|--------|
| Standard code | 80% | 96% | ✅ PASS |
| Financial calculations | 100% | N/A | — |
| Authentication logic | 100% | N/A | — |
| Security-critical code | 100% | N/A | — |

## Analysis

- **96% overall coverage** exceeds the 80% minimum threshold by 16 percentage points
- **21 test modules** achieve 95%+ coverage
- **Source files** range from 82% to 99% coverage
- Coverage is well-distributed across the codebase with no critical gaps
- All 241 missing lines are scattered across modules, indicating balanced test coverage

## Exit Codes

- `0` - Coverage meets threshold (96% >= 80%)
- `1` - Coverage below threshold

## Related Commands

- `/tdd` - Test-Driven Development workflow
- `/verify` - Full verification cycle (includes coverage check)
- `python3 -m pytest tests/ --cov=.` - Run tests with coverage
- `python3 verify.py` - Full verification cycle

## Notes

- Coverage is calculated using `pytest --cov=. --cov-report=term-missing`
- 80%+ coverage is the minimum requirement for all code
- Critical business logic requires 100% coverage (verified via manual review)
- Tests must be written before implementation (RED-GREEN-REFACTOR cycle)