# Refactor Clean Command

Analyze and clean up the Python codebase: $ARGUMENTS

## Purpose

Run a comprehensive verification cycle to ensure the Python codebase is in a valid state. This command runs linting, type checking, and other quality checks to verify that changes are correct and complete.

## Workflow

1. **Run Linting** - Execute ruff to check code style and find issues
2. **Type Checking** - Run mypy to validate type safety
3. **Security Scan** - Check for secrets and vulnerabilities
4. **Test Coverage** - Ensure test coverage meets minimum threshold (80%)
5. **Dead Code Analysis** - Find unused functions, variables, and imports

## Detection Phase

### Run Analysis Tools

```bash
# Run ruff for linting and unused code detection
python3 -m ruff check .

# Run ruff with auto-fixes
python3 -m ruff check --fix .

# Run mypy for type checking
python3 -m mypy . --ignore-missing-imports

# Run pyflakes for error checking
python3 -m pyflakes .

# Run pylint for detailed code analysis
python3 -m pylint . --errors-only
```

### Manual Checks

- Unused functions (no callers)
- Unused variables
- Unused imports
- Commented-out code
- Unreachable code
- Duplicate code patterns

## Removal / Refactoring Phase

### Before Refactoring

1. **Search for usage** - grep, find references
2. **Check tests** - no test depends on the code being removed
3. **Verify build** - build step succeeds
4. **Document changes** - git commit message

### Safe Refactoring Order

1. Fix linting issues first (ruff --fix)
2. Address type warnings (mypy)
3. Remove unused imports
4. Remove unused private functions
5. Consolidate duplicate code patterns
6. Remove dead code branches

### Consolidation Phase

#### Identify Duplicates

- Similar functions with minor differences
- Copy-pasted code blocks
- Repeated patterns across files

#### Consolidation Strategies

1. **Extract utility function** - for repeated logic
2. **Create helper function** - for similar operations
3. **Use default arguments** - to reduce function count
4. **Create shared constants** - for magic values

## Verification

After cleanup:

1. `python3 -m ruff check .` - no new lint errors
2. `python3 -m mypy . --ignore-missing-imports` - type checks pass
3. `python3 -m pyflakes .` - no new errors
4. `python3 -m pytest tests/ -q` - all tests pass
5. Manual review - verify functionality works

## Report Format

```
Refactor Clean Analysis
======================

Linting Issues Fixed:
- [list of ruff issues fixed]

Type Checking:
- mypy: [pass/fail, any warnings]

Dead Code Removed:
- [list of unused functions/variables removed]

Duplicates Consolidated:
- [list of consolidated code]

Remaining (manual review needed):
- [items needing attention]

Testing:
- All tests passing: [yes/no]
- Coverage: [percentage]

Overall Status: PASS / FAIL
```

## Examples

### Basic refactor clean

```
/refactor-clean
```

### Fast verification (skip some checks)

```
/refactor-clean --fast
```

### Full verification with all checks

```
/refactor-clean --full
```

## Related Commands

- `/verify` - Full verification loop
- `/tdd` - Test-Driven Development workflow
- `/test-coverage` - Analyze test coverage in detail
- `/security` - Run comprehensive security review