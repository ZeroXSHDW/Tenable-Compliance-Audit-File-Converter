---
description: Strict red-green-refactor TDD loop for this repo
---

Work on: $ARGUMENTS

If no target is given, pick the smallest untested behavior in the most recently
changed module (check `git log --oneline -5` and the existing tests) and state
your choice before writing any code.

Follow strict Test-Driven Development, one small cycle at a time:

1. RED — Write a single failing pytest test in `tests/` that captures the next
   smallest behavior. Run `python3 -m pytest` and confirm the new test fails
   for the expected reason (not an import error or typo). Show the failure.
2. GREEN — Make the minimal production change that makes the test pass. No
   extra features, no speculative abstractions. Re-run `python3 -m pytest`
   until the whole suite is green.
3. REFACTOR — Clean up the new test and production code (deduplicate, clarify
   names, keep line length ≤ 120). Verify with `python3 -m ruff check .` and
   `python3 -m mypy .`, then re-run the tests. Do not add behavior in this
   step.

Rules:
- Never write production code before a failing test demands it.
- Keep each cycle small; prefer many tiny cycles over one big change.
- If the target is a bug, first write a test that reproduces it (the test must
  fail), then make it pass.
- Environment notes: the interpreter is `python3` (`python` is not on PATH);
  tests live in `tests/` with fixtures in `tests/fixtures/`; the pipeline
  modules are top-level scripts, not an installable package.
- If the working tree was clean when you started, commit after each completed
  cycle with a concise `tdd:` message naming the behavior added.
- Finish with a short summary: cycles completed, tests added, and the final
  pytest / ruff / mypy status.
