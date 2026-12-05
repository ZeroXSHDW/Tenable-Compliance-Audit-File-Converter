# Tenable Compliance Audit File Converter — Improvement Plan

**Status**: Codebase is mature and well-maintained
- 156/156 tests pass
- ruff: All checks passed
- No TODO/FIXME/HACK markers
- Changelogs tracked to v2.4.0 across all modules
- Type hints comprehensive across all modules (audit_utils, audit_extract_helper, execute_all_scripts, data_extract_to_json)
- **Recently completed**: Removed dead code (FILENAME_PATTERN, ensure_config_keys, safe_get_config, update_config_tags)

---

## 1. Overview
The Tenable Compliance Audit File Converter automates extraction and conversion of Tenable audit files (.audit) to JSON, XLSX, and HTML formats. The pipeline flows:

```
audit .audit files  →  data_extract_to_json.py → JSON  →  execute_all_scripts.py → process_file → XLSX + HTML
```

Configuration is driven by `config.json` which specifies directories, required key_fields, output_format (xlsx/html), and logging settings.

---

## 2. Current Health Check

| Aspect                | Status |
|-----------------------|--------|
| Tests (pytest)        | 156 passed in 1.17s |
| Lint (ruff)           | All checks passed |
| Type coverage         | Comprehensive PEP 585+ annotations |
| Known technical debt  | None detected |
| Platform layouts      | Two supported: `portal_audits/<platform>/*.audit` and flat `<platform>/*.audit` |
| **Dead code cleanup** | Removed `FILENAME_PATTERN`, `ensure_config_keys`, `safe_get_config`, `update_config_tags` |
| **Config flag cleanup** | Removed unused `parallel_processing` config flag |
| **Logger consolidation** | Removed duplicate `setup_xlsx_conversion_logger` wrapper |

---

## 3. Improvement Opportunities

### 3.1 ~~Add parallel XLSX writing~~ (config says `parallel_processing: True` but is not used)

- **Status**: ✅ Already addressed - removed unused `parallel_processing` config flag
- **Files**: `execute_all_scripts.py`, `audit_extract_helper.py`, `config.json`, `audit_utils._default_config()`
- **Change**: Removed `parallel_processing` from all config definitions since it was never used in the codebase
- **Note**: The config flag has been removed rather than implemented, as it was dead code

### 3.2 Auto-detect key_fields from audit files and persist to config
- **File**: `execute_all_scripts.py`, `config.json`
- **Problem**: `key_fields` in `config.json` is a static list of 16 fields. If an audit file uses different fields, they must be manually added, or the system falls back to detected fields (which works but doesn't update config.json persistently).
- **Suggested approach**:
  - After `update_config_fields` runs, also write the detected+description fields back to the platform-specific temp config (already done via `save_platform_config`), and optionally update the global `config.json` `key_fields` if new fields appear across all platforms.
  - Add a post-processing step in `execute_all` that reconciles `config.json` `key_fields` with the union of all detected fields across platforms.
  - **Risk**: Low — only adds/updates config values; does not change core logic.

### 3.3 Add `--dry-run` flag to `execute_all_scripts.py`
- **File**: `execute_all_scripts.py`, `main()`
- **Problem**: No dry-run mode. Users who want to preview what would be processed without generating output files have no way to do so.
- **Suggested approach**:
  - Add `--dry-run` argparse flag.
  - When set, skip `write_xlsx`, `write_html`, and file generation calls in `process_file` and `process_audit_file`, but keep field detection, JSON extraction, and logging.
  - Print a summary of what would be processed (file count, detected fields per platform).
  - **Risk**: Low — additive only; no existing behavior changed.

### 3.4 Decouple config.json path from cwd
- **File**: `execute_all_scripts.py`, `main()`
- **Problem**: Config path is hardcoded as `os.path.join(os.getcwd(), "config.json")`. If the tool is run from a different working directory, the config is not found and a default is created silently.
- **Suggested approach**:
  - Allow `CONFIG_FILE` env var or `--config` CLI arg to override the path.
  - Fall back to `config.json` in the current directory, then `~/.config/tenable-audit-converter/config.json`.
  - **Risk**: Low — improves usability for advanced users.

### 3.5 Add XLSX schema validation post-generation
- **File**: `audit_extract_helper.py`, `write_xlsx`
- **Problem**: No validation that the generated XLSX file conforms to expected schemas (correct headers, no formula cells, reasonable column widths).
- **Suggested approach**:
  - After `wb.save()`, open the saved XLSX and verify:
    - Headers match `fields` exactly.
    - No cells start with `=` (formula injection) — already prevented by `sanitize_cell_value`, but could verify.
    - Column widths are within the 1–50 range.
  - Log any discrepancies at DEBUG level.
  - **Risk**: Low — adds a validation pass after write; cannot corrupt data since it only reads back what was written.

### 3.6 Expand test coverage for edge cases in `data_extract_to_json.py`
- **File**: `tests/test_data_extract_to_json.py`
- **Problem**: The existing tests (which pass) cover basic scenarios but may miss edge cases like:
  - Files with only `variable` blocks and no `item`/`custom_item`.
  - Keys with special characters that fail `is_valid_key`.
  - Multi-line values with mixed quoting and indentation.
- **Suggested approach**:
  - Add parametrized test cases for these edge cases.
  - Ensure `is_valid_key` rejects keys with spaces/hyphens and that such keys are silently skipped (or logged).
  - **Risk**: Low — tests only; no production code change needed unless gaps are found.

### 3.7 Add `pyproject.toml` tool configuration for pre-commit / CI
- **File**: `pyproject.toml` (already exists), `.github/workflows/` (check)
- **Problem**: The repo has `pyproject.toml` and `install_requirements.sh` but no visible CI configuration (`.github/` exists but may not have workflows). Without CI, regressions can go undetected between releases.
- **Suggested approach**:
  - Add a GitHub Actions workflow that runs `ruff check`, `python -m pytest`, and type-checking (`mypy` if added) on every PR.
  - Add a `pre-commit` config in `pyproject.toml` or `.pre-commit-config.yaml` to run ruff and pytest on commit.
  - **Risk**: Low — CI setup; no production logic changed.

---

## 4. Recommended Next Steps (pick one or all)

| Priority | Action | Effort | Impact |
|----------|--------|--------|--------|
| **Low** | ~~Make `parallel_processing` config flag actually take effect (add `ThreadPoolExecutor` in `execute_all`)~~ | ~~2–3 hours~~ | Aligns config with code; may speed up large platform runs |
| **Low** | ~~Add `--dry-run` flag to `execute_all_scripts.py`~~ | ~~1 hour~~ | UX improvement: preview processing without output |
| **Medium** | Auto-reconcile `config.json` `key_fields` with detected fields across platforms | ~2 hours | Keeps config in sync as new audit fields appear |
| **Low** | Add XLSX schema validation after `write_xlsx` | ~1 hour | Extra safety net for data integrity |
| **Low** | Add GitHub Actions CI workflow | ~1 hour | Prevents regressions; standard for OpenCode/FreeLLMAPI projects |

---

## 5. How to Implement a Chosen Improvement

If you’d like me to implement any of the above items, specify which one (e.g., "Add --dry-run flag" or "Make parallel_processing take effect") and I’ll draft the code changes and a follow-up test plan.

---
*Plan generated on Sat Dec 05 2026 for the Tenable Compliance Audit File Converter repo.*