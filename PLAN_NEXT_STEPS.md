# Tenable Compliance Audit File Converter — Next Steps Plan

**Status**: In Progress - tasks completed and pending

## Overview
This plan covers the implementation status of tasks from the IMPLEMENTATION_PLAN.md. 

---

## Completed Tasks ✅

### Task 2.2: Refactor Field Detection ✅ COMPLETED
**Status:** Completed  
**Files:** `execute_all_scripts.py`, `field_detection.py`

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

**Test Results:** All 266 existing tests pass

**Dependencies:**
- Builds on the auto-detection already implemented (completed in Task 3.3 of PLAN.md)
- Integrates with the config path decoupling (Task 3.4, already completed)

---

## Pending Tasks

### Task 2.1: Add Field Length Limits
**Status**: Not Started  
**Files**: `data_extract_to_json.py`  
**Effort**: ~2 hours  
**Impact**: Medium — prevents overly long field values from causing issues in downstream formats (XLSX/HTML)

**Implementation Plan**:
- Define maximum field length constants (e.g., `MAX_FIELD_LENGTH = 256`, `MAX_SHORT_FIELD_LENGTH = 64`)
- Add validation in `data_extract_to_json.py` when extracting fields from audit files
- Log warnings when fields exceed length limits
- Ensure XLSX writing respects column width constraints

**Dependencies**:
- Should work with existing field detection logic (Task 2.2, now completed)
- Compatible with XLSX schema validation (Task 3.1, already completed)

---

### Task 3.2: Improve HTML Rendering
**Status**: Not Started  
**Files**: `audit_extract_helper.py`  
**Effort**: ~2 hours  
**Impact**: Medium — improves visual quality and readability of generated HTML reports

**Implementation Plan**:
- Add proper HTML5 document structure (`<!DOCTYPE html>`, `<html>`, `<head>`, `<body>`)
- Add CSS styling for better table readability (font families, borders, padding, zebra striping)
- Improve table semantics (`<thead>`, `<tbody>`, `<th>` elements)
- Add support for responsive layout or overflow handling
- Ensure HTML validation (no broken tags, proper escaping)
- Add tests for HTML output format and content

**Dependencies**:
- Should be compatible with XLSX schema validation (already completed)
- Should work with the existing data extraction pipeline

---

## Summary of Work

| Priority | Task | Effort | Impact | Status |
|----------|------|--------|--------|--------|
| **Medium** | Task 2.1: Add field length limits | ~2 hours | Medium | Not Started |
| **Medium** | Task 3.2: Improve HTML rendering | ~2 hours | Medium | Not Started |

**Completed:** Task 2.2 (Refactor field detection) ✅

**Total remaining effort**: ~4 hours

---

## Success Criteria

- [ ] All new functions have type hints per project conventions
- [ ] All new functions have unit tests with 80%+ coverage
- [ ] Ruff passes without errors or fixable warnings
- [ ] XLSX output still validates correctly with existing schema validation
- [ ] HTML output is well-formed and styled
- [ ] No breaking changes to existing CLI behavior
- [ ] All 266+ existing tests continue to pass