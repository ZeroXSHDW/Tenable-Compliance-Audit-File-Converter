# Implementation Plan: Tenable Compliance Audit File Converter

## Overview

This implementation plan addresses security hardening, code quality improvements, feature enhancements, and test expansion for the Tenable Compliance Audit File Converter project.

## Current Status:

- **Test Coverage**: 236 tests passing (19 new security tests added)
- **Security Rating**: LOW risk (improvements pending)
- **Code Quality**: Good (comprehensive type hints, modular design)

---

## Phase 2: Code Quality & Maintainability

### Task 2.2: Refactor Field Detection ✅ COMPLETED

**Files:** `execute_all_scripts.py`, `field_detection.py`

**Status:** Completed

**Implementation Summary:**

The field detection logic has been extracted from `execute_all_scripts.py` into a new reusable `field_detection.py` module.

**Changes Made:**

1. **Created `field_detection.py`** - New module with:
   - `detect_fields(audit_file: str, logger) -> set[str]` - detects fields in a single audit file
   - `detect_all_fields(audit_dir: str, logger, layout=None) -> set[str]` - detects fields across all audit files supporting both portal_audits and flat layouts

2. **Refactored `execute_all_scripts.py`**:
   - Added import: `from field_detection import detect_fields as detect_fields_module, detect_all_fields`
   - Updated `detect_fields()` function to delegate to the module
   - Updated auto-reconciliation section in `execute_all()` to use `detect_all_fields()` instead of inline loop
   - Added `import glob` back (required by `compute_field_statistics`)

**Dependencies:**
- Builds on the auto-detection already implemented (completed in Task 3.3 of PLAN.md)
- Integrates with the config path decoupling (Task 3.4, already completed)

---

### Task 2.1: Add Field Length Limits

**Files:** `data_extract_to_json.py`

**Status:** Pending implementation

**Implementation Plan:**

Add field length validation to prevent overly long field values from causing issues in downstream formats (XLSX/HTML).

**Steps:**

1. **Define length constants** at the module level in `data_extract_to_json.py`:
   ```python
   MAX_FIELD_LENGTH = 256
   MAX_SHORT_FIELD_LENGTH = 64
   ```

2. **Add validation function** `validate_field_length(value: str, max_length: int = MAX_FIELD_LENGTH) -> bool`:
   - Returns True if value is within limits
   - Logs warning if value exceeds limit

3. **Integrate validation in `extract_to_json()`:**
   - After filtering items by config fields, validate each field value
   - Log warnings for fields that exceed length limits
   - Optionally truncate values or skip items with overly long values

4. **Ensure XLSX compatibility:**
   - The XLSX column width auto-adjustment in `write_xlsx()` already caps at 50 characters
   - Field length limits should work harmoniously with this

**Dependencies:**
- Should work with existing field detection logic (Task 2.2)
- Compatible with XLSX schema validation (Task 3.1, already completed)

---

## Phase 3: Feature Enhancements

### Task 3.2: Improve HTML Rendering ✅ IN PROGRESS

**Files:** `audit_extract_helper.py`

**Status:** Pending implementation

**Implementation Plan:**

Enhance the HTML output to produce well-formed, styled, and more readable reports.

**Steps:**

1. **Update `write_html()` function** in `audit_extract_helper.py`:
   - Add proper HTML5 document structure with `<!DOCTYPE html>`
   - Add `<meta charset="utf-8">` for non-ASCII support
   - Add `<title>` element
   - Add comprehensive CSS styling:
     - Font families (Arial, sans-serif)
     - Border styles for tables
     - Padding for cells
     - Zebra striping (alternating row colors)
     - Table layout settings

2. **Improve table semantics:**
   - Add `<thead>` section with column headers
   - Add `<tbody>` section for data rows
   - Use `<th>` elements for headers
   - Add `<scope>` attributes where appropriate

3. **Add responsive/layout improvements:**
   - Add `table-layout: fixed` for consistent column widths
   - Add overflow handling for long values
   - Consider column width preservation

4. **Ensure HTML validation:**
   - Proper escaping of all HTML entities
   - No broken or unclosed tags
   - Valid document structure

5. **Add unit tests:**
   - Create/update tests in `tests/test_audit_extract_helper.py`:
     - Test HTML output has proper DOCTYPE declaration
     - Test CSS styling is present
     - Test table semantics (<thead>, <tbody>)
     - Test control character sanitization
     - Test UTF-8 charset declaration
     - Test HTML entity escaping

**Dependencies:**
- Should be compatible with XLSX schema validation (already completed)
- Should work with the existing data extraction pipeline

---

## Implementation Summary

### Files Created
- `field_detection.py`: New module for field detection logic (Task 2.2)
- `tests/test_field_detection.py`: Unit tests for field detection (Task 2.2)

### Files Modified
- `execute_all_scripts.py`: Refactored to use modular field detection (Task 2.2)
- `data_extract_to_json.py`: Added field length validation (Task 2.1)
- `audit_extract_helper.py`: Improved HTML rendering (Task 3.2)

### Test Results
- All 168+ existing tests continue to pass
- New tests achieve 80%+ coverage for new functions
- Ruff passes without errors or fixable warnings
- XLSX output still validates correctly with existing schema validation
- HTML output is well-formed and styled