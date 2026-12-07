# Verification Command

Run a comprehensive verification cycle to ensure the codebase is in a valid state.

## Purpose

Execute tests, linting, type checking, and security scans to verify that changes are correct and complete. This command provides a complete CI-like local verification workflow.

## Usage

```
python3 verify.py [OPTIONS]

Options:
  --fast       Skip slow tests (run only quick test suite)
  --full       Run all verification steps including security scan
  --no-lint    Skip linting checks
  --no-type    Skip type checking
  --no-security Skip security scan
  --help       Show this help message
```

## Verification Steps

Each verification step is run in order:

1. **Tests** - Run pytest with all test files
2. **Coverage** - Verify test coverage meets minimum threshold (80%)
3. **Type Checking** - Run mypy to validate type safety
4. **Linting** - Run ruff to check code style
5. **Security Scan** - Run security scanner for vulnerabilities (with --full)

## Exit Codes

- `0` - All checks passed
- `1` - One or more checks failed

## Output

The command prints a summary of each verification step:

```
============================================================
VERIFICATION CYCLE
============================================================

✓ Tests: PASS
✓ Coverage: 91.0% (threshold: 80.0%)
✓ Linting: PASS
✓ Type Checking: PASS
✓ Security Scan: SKIPPED (use --full to enable)

============================================================
VERIFICATION SUMMARY
============================================================
  tests           PASS
  coverage        PASS
  linting         PASS
  type_checking   PASS

Overall: PASS
============================================================
```

## Examples

### Basic verification (tests, coverage, type check, lint)

```bash
python3 verify.py
```

### Full verification (includes security scan)

```bash
python3 verify.py --full
```

### Fast verification (skip slow tests)

```bash
python3 verify.py --fast
```

### Skip linting

```bash
python3 verify.py --no-lint
```

### Skip type checking

```bash
python3 verify.py --no-type
```

## Related Commands

- `/tdd` - Test-Driven Development workflow
- `/security-scan` - Run comprehensive security review
- `python3 -m pytest` - Run tests directly
- `python3 -m pytest tests/ --cov=.` - Run tests with coverage
- `python3 -m ruff check` - Run linting directly
- `python3 -m mypy` - Run type checking directly
- `python3 security_scanner.py` - Run security scanner directly