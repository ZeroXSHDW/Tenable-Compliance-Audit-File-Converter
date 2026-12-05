# Build Fix Command

Fix build, lint, and type errors with minimal changes for the Tenable Compliance Audit File Converter.

## Purpose

Reproduce build failures, diagnose the root cause, and apply the smallest possible fix. This command never refactors, renames, or improves code beyond what is required to make the build gates pass.

## Usage

```
/build-fix [OPTIONS] [PATH]
```

## Build Gates

The project is verified by three gates (configured in `pyproject.toml`):

| Gate | Command | Gate passes when |
|------|---------|------------------|
| Lint | `python -m ruff check .` | No findings |
| Types | `python -m mypy .` | `Success: no issues found` |
| Tests | `python -m pytest` | All tests pass |

## Workflow

1. **Reproduce** - Run the failing gate and capture the full, untruncated error output
2. **Isolate** - Identify the first error (fixes cascade; later errors are often noise)
3. **Diagnose** - Read the flagged code and its callers/tests before changing anything
4. **Fix minimally** - Apply the smallest change that resolves the error:
   - Prefer fixing the implementation over weakening the check
   - Never silence an error with `# type: ignore` or `# noqa` without a justification comment
   - Never weaken or skip tests to make the suite pass
5. **Verify** - Re-run all three gates, not just the one that failed, to catch regressions
6. **Report** - Summarize root cause, the fix, and verification results

## Rules

- Minimal diffs only - no drive-by refactoring, reformatting, or dependency changes
- Fix the root cause, not the symptom (e.g., a stale import beats an added import)
- One fix per root cause; re-run the gates after each fix
- If a fix requires a design decision, stop and ask instead of guessing

## Output

Returns a summary including:
- The failing gate and its exact error output
- Root-cause explanation (one or two sentences)
- The files changed and what changed in them
- Final gate results (lint/types/tests: PASS/FAIL)

## Examples

### Basic build fix
```
/build-fix
```

### Fix errors under a single path
```
/build-fix audit_extract_helper.py
```

## Related Commands

- `/verify` - Run full verification cycle (tests, linting, security)
- `/tdd` - Test-Driven Development workflow
- `/test-coverage` - Analyze test coverage in detail

## Notes

- This is a Python project; there is no TypeScript toolchain despite the legacy command name
- Test files are excluded from the strict mypy check but still must pass pytest and ruff
- `ruff`, `mypy`, and `pytest` run via `python -m`; no virtualenv activation is required
