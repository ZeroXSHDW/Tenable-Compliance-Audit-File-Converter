# TDD Command

Test-Driven Development workflow for the Tenable Compliance Audit File Converter.

## Purpose

Enforce a strict test-driven development cycle with 80%+ code coverage minimum. This command guides you through the RED-GREEN-REFACTOR cycle ensuring proper test coverage for this Python codebase.

## Usage

```
/tdd [--domain <area>] [--feature <name>]
```

## TDD Cycle (MANDATORY)

```
RED → GREEN → REFACTOR → REPEAT
```

## Workflow Steps

### Step 1: Define Interfaces (SCAFFOLD)

- Identify the function, module, or feature to implement
- Define the expected inputs and outputs
- Write the function signature with `raise NotImplementedError`

### Step 2: Write Failing Tests (RED)

- Write tests that exercise the interface
- Include:
  - **Happy path** - normal usage
  - **Edge cases** - empty inputs, null values, boundary values
  - **Error conditions** - invalid inputs, expected exceptions
- Run tests - verify they FAIL (RED phase)
- Minimum 80% coverage for standard code, 100% for financial/security-critical code

### Step 3: Implement Minimal Code (GREEN)

- Write just enough code to make tests pass
- No premature optimization
- Run tests - verify they PASS (GREEN phase)
- Use existing project patterns and utilities

### Step 4: Refactor (IMPROVE)

- Extract constants, improve naming
- Remove duplication
- Run tests - verify they still PASS
- Ensure coverage remains above 80%

### Step 5: Check Coverage

- Run: `python -m pytest tests/ --cov=--report=term-missing`
- Target: 80% overall coverage
- 100% for:
  - Financial calculations
  - Authentication logic
  - Security-critical code
- Add more tests if coverage is insufficient

## Test Types to Include

- **Unit Tests**: Individual functions and utilities
- **Integration Tests**: API endpoints, database operations (if applicable)
- **Edge Cases**: Empty, null, max values, boundaries
- **Error Conditions**: Invalid inputs, failure scenarios

## Coverage Requirements

| Code Type | Minimum |
|-----------|---------|
| Standard code | 80% |
| Financial calculations | 100% |
| Authentication logic | 100% |
| Security-critical code | 100% |

## Examples

### Basic TDD Cycle

```
1. /tdd --domain audit --feature parse_audit_file
2. Write test for parse_audit_file() function
3. Run tests - they should FAIL
4. Implement parse_audit_file() minimally
5. Run tests - they should PASS
6. Refactor and verify coverage >= 80%
```

### With Specific Feature

```
/tdd --feature data_extraction
```

## Related Commands

- `/verify` - Run full verification cycle (includes tests, linting, security)
- `/test-coverage` - Analyze test coverage in detail
- `/security` - Run comprehensive security review

## Notes

- Tests must be written BEFORE implementation (RED phase first)
- Never skip the RED phase - tests should fail before implementation
- Use existing test fixtures in `tests/fixtures/`
- Follow project's Python coding standards (ruff configured in pyproject.toml)
- Critical business logic requires 100% coverage