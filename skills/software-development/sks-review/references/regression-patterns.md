# Regression Coverage (Bug-Fix and Same-Model Diffs)

Load when the diff fixes a reported bug, or adds a field, branch, or
path to a shape that exists on more than one path (sandbox vs
production, stub vs real backend, feature-flag branches). The premise:
when the same model writes and reviews the code, the review carries
the assumptions that produced the bug — only a deterministic test at
the failure shape checks something the author cannot share a blind
spot with.

## Bug-fix diffs

Every bug fix carries a regression test, or records why automation is
not currently possible plus the manual verification steps:

- The test reproduces the real failure shape — the actual input, path,
  and boundary from the report — not an easier similar input.
- It fails before the fix and passes after; if the old code cannot be
  run, record the reproduction basis and what remains unverified.
- A fix without a regression test and without a recorded manual exit
  is a finding: the defect can silently return on the next change.
- A diff that deletes, weakens, or quarantines a test to go green is
  blocking unless the risk and the manual exit are recorded.

Test where bugs were found, not everywhere. Bugs cluster in the complex
areas (auth, multi-path logic, state management), and one test per
found bug closes that exact regression for good. Coverage percentage is
never the goal; regression prevention is.

## Pattern checklist

The regression shapes a same-model diff produces most often:

- **Path mismatch** — the fix lands on one path and not its twin
  (sandbox vs production, stub vs real, one flag branch): assert the
  same response shape on every path.
- **Partial field addition** — a new field is added to the response but
  not to the query or serializer that feeds it: assert every required
  field is present, never undefined.
- **Error-state leakage** — an error path sets the error state but
  leaves stale data from the previous load: assert related state is
  cleared on error.
- **Missing rollback** — an optimistic update is not restored when the
  backing call fails: assert the previous state is restored.
- **Null masked by a cast** — a type cast hides an undefined or null
  value: assert the field is present and of the expected shape.

A finding on any of these qualifies when the diff touches the pattern's
surface; anchor it at the path the fix missed.

## Coverage evidence

Before treating a test claim as covered, confirm: the test file exists;
assertions verify behavior, not just "called" or an HTTP 200; the
command runs with exit code 0 in the repo's standard runner; and the
evidence matches the input and expected behavior the report names. A
test count or a green CI is not evidence that a rule is protected.
