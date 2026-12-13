---
description: Review code changes for quality, style, and best practices
---

# Code Review

## Purpose

Review code changes for quality, style, best practices, and potential issues. Provides detailed feedback on code structure, readability, maintainability, and correctness.

## Usage

````md
/code-review [file-path]

/code-review --all  # Review all changed files
/code-review --focus area  # Focus on specific area (e.g., security, performance, type-checking)
````

## Workflow

1. **Identify changed files** - Determine which files to review (all changed files or specific path)
2. **Analyze code quality** - Check for style issues, potential bugs, security vulnerabilities, and best practices
3. **Provide feedback** - Generate a comprehensive review with specific comments and suggestions
4. **Action items** - Summarize key findings and recommended changes

## Output

A detailed code review report including:

- Overall assessment of code quality
- Specific issues found with line references
- Suggestions for improvement
- Security considerations
- Performance observations
- Compliance with project conventions
- Priority-ranked action items

The review focuses on practical, actionable feedback that helps improve code maintainability and reduces technical debt.