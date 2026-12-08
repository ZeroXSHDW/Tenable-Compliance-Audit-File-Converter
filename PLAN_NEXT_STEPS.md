# Tenable Compliance Audit File Converter — Next Steps Plan

**Status**: Planning phase - pending implementation tasks identified

## Overview
This plan covers the remaining implementation tasks from the IMPLEMENTATION_PLAN.md that are marked as "Not Started". These tasks focus on code quality improvements and feature enhancements.

---

## Phase 2: Code Quality & Maintainability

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
- Add tests for edge cases (empty strings, very long strings, boundary values)

**Dependencies**:
- Should work with existing field detection logic (Task 2.2)
- Compatible with XLSX schema validation (Task 3.1, already completed)

---

### Task 2.2: Refactor Field Detection
**Status**: Not Started  
**Files**: `execute_all_scripts.py`  
**Effort**: ~3 hours  
**Impact**: Medium — improves code modularity and testability of the field detection pipeline

**Implementation Plan**:
- Extract field detection logic into a reusable function or module
- Decouple field detection from the main `execute_all()` loop
- Make field detection pluggable for different platform layouts
- Add unit tests for the refactored field detection
- Ensure auto-reconciliation of `config.json` `key_fields` still works correctly

**Dependencies**:
- Builds on the auto-detection already implemented (completed in Task 3.3 of PLAN.md)
- Should integrate with the config path decoupling (Task 3.4, already completed)

---

## Phase 3: Feature Enhancements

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

## Summary of Pending Work

| Priority | Task | Effort | Impact | Status |
|----------|------|--------|--------|--------|
| **Medium** | Task 2.1: Add field length limits | ~2 hours | Medium | Not Started |
| **Medium** | Task 2.2: Refactor field detection | ~3 hours | Medium | Not Started |
| **Medium** | Task 3.2: Improve HTML rendering | ~2 hours | Medium | Not Started |

**Total estimated effort**: ~7 hours

---

## Recommended Implementation Order

1. **Task 2.2 (Refactor field detection)** — Foundation for other tasks; enables better testing
2. **Task 2.1 (Add field length limits)** — Uses/refines the refactored detection
3. **Task 3.2 (Improve HTML rendering)** — Independent feature enhancement; visual improvement

---

## Success Criteria

- [ ] All new functions have type hints per project conventions
- [ ] All new functions have unit tests with 80%+ coverage
- [ ] Ruff passes without errors or fixable warnings
- [ ] XLSX output still validates correctly with existing schema validation
- [ ] HTML output is well-formed and styled
- [ ] No breaking changes to existing CLI behavior
- [ ] All 168+ existing tests continue to pass

---
*Plan generated on Tue Dec 08 2026 for the Tenable Compliance Audit File Converter repo.*