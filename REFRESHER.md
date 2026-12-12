# Refresher: /refactor-clean Command

This command triggers the **refactor-cleaner agent** to analyze and clean up the Python codebase.

## What it does

The `/refactor-clean` command runs a comprehensive verification and cleanup cycle:

### Detection Phase
- Runs `ruff check .` for linting and unused code detection
- Runs `ruff check --fix .` for auto-fixes
- Runs `mypy . --ignore-missing-imports` for type checking
- Runs `pyflakes .` for error checking
- Runs `pylint . --errors-only` for detailed analysis
- Manual checks for unused functions, variables, imports, commented-out code, unreachable code, duplicate patterns

### Refactoring Phase
- Fix linting issues first (ruff --fix)
- Address type warnings (mypy)
- Remove unused imports
- Remove unused private functions
- Consolidate duplicate code patterns
- Remove dead code branches

### Verification Phase
- `python3 -m ruff check .` - no new lint errors
- `python3 -m mypy . --ignore-missing-imports` - type checks pass
- `python3 -m pyflakes .` - no new errors
- `python3 -m pytest tests/ -q` - all tests pass
- Manual review of functionality

### Report Format
Generates a report covering:
- Linting issues fixed
- Type checking results
- Dead code removed
- Duplicates consolidated
- Remaining items needing manual review
- Test status and coverage
- Overall PASS/FAIL status

## Current Codebase Status

As of the last analysis (Sun Dec 06 2026), the codebase is **already clean**:

✅ All 8 source files pass type checking and linting
✅ No unused imports or dead code detected
✅ All 217 tests pass with 100% success rate
✅ 94% overall test coverage
✅ No security vulnerabilities found
✅ Historical dead code already removed (v2.0.0-v2.4.0)

## Usage

```bash
/refactor-clean        # Full analysis and cleanup
/refactor-clean --fast  # Skip some checks
/refactor-clean --full  # Full verification with all checks
```

## Related Commands
- `/verify` - Full verification loop
- `/tdd` - Test-Driven Development workflow
- `/test-coverage` - Analyze test coverage in detail
- `/security` - Run comprehensive security review