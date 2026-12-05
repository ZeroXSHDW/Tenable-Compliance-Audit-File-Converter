# Verification Loop

## Purpose

Run a comprehensive verification cycle to ensure the codebase is in a valid state. This command runs tests, linting, type checking, and other quality checks to verify that changes are correct and complete.

## Usage

```
/verify [OPTIONS]
```

## Workflow

1. **Run Tests** - Execute the test suite to verify all tests pass
2. **Type Checking** - Run type checking to validate type safety
3. **Linting** - Check code style and formatting
4. **Security Scan** - Verify no secrets or vulnerabilities
5. **Coverage Check** - Ensure test coverage meets minimum threshold (80%)

## Output

Returns a summary of verification results including:
- Test results (pass/fail)
- Coverage percentage
- Linting issues
- Security findings
- Overall verification status (PASS/FAIL)

## Examples

### Basic verification
```
/verify
```

### Fast verification (skip slow tests)
```
/verify --fast
```

### Full verification
```
/verify --full
```

## Related Commands

- `/tdd` - Test-Driven Development workflow
- `/test-coverage` - Analyze test coverage in detail
- `/security` - Run comprehensive security review
- `/code-review` - Review code for quality