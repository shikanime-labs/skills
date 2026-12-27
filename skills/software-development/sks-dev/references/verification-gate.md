# Verification gate: evidence, the pre-PR report, and completion

## Contents

- [RED/GREEN discipline](#redgreen-discipline)
- [Evidence report](#evidence-report)
- [Pre-PR verification phases](#pre-pr-verification-phases)
- [Verification report](#verification-report)
- [Completion-gate rules](#completion-gate-rules)

Load this reference before opening a PR or declaring a unit done
(`SKILL.md`, "Test-first and pre-PR verification"). It carries the
evidence shapes and the report contract the body summarizes.

## RED/GREEN discipline

A behavior change starts with a test that fails for the intended
reason:

- RED is valid only when the test target compiles, the new or changed
  test actually ran, and it failed for the intended gap — the bug
  being fixed or the missing implementation. A failure caused by an
  unrelated syntax error, broken test setup, or missing dependency
  is not RED. A compile failure is itself the RED signal when the
  new test exercises the buggy path.
- A test that was only written, never compiled and executed, does
  not count. Do not touch production code until RED is confirmed.
- Implement the minimal change to GREEN, then rerun the same test
  target and confirm the previously failing test passes. Only then
  refactor, keeping the suite green.
- Keep the RED → GREEN sequence auditable: one commit per stage
  (failing test, minimal fix, optional refactor). If the stages are
  squashed later, copy the stage summary into the PR body so a
  reviewer can still see what was verified.
- Keep a mapping from task to test target to RED evidence to GREEN
  evidence; it is the source of the evidence report below.

## Evidence report

After GREEN, write a short factual index of what the test code
proves — not a replacement for the tests:

- Per behavior: the validation command actually run, an output
  excerpt (RED and GREEN when applicable), and what the passing test
  guarantees.
- A guarantee table: `| # | What is guaranteed | Test or command |
  Type | Result | Evidence |`.
- Coverage and known gaps: the coverage command and result when the
  project has one; explain intentional gaps, skipped tests, and
  untested follow-ups. Never substitute a lower threshold than the
  project requires, and never report missing coverage as passing.
- Quote actual commands and outcomes. Never invent a PASS for a test
  that did not run.

## Pre-PR verification phases

Run the repository's own check definitions with its installed, pinned
toolchain. Review changed or unfamiliar scripts before running them.
A missing required command is reported as a prerequisite — never
silently substituted with a floating tool.

1. Build — check the actual exit status before summarizing output;
   when the build fails, stop dependent checks and report the cause.
2. Types — the repo's configured type-check command.
3. Lint — the configured lint target; record exit status,
   diagnostics, and warnings.
4. Tests — local or dedicated test resources only. A test config
   that points at a shared or production database or API stops and
   is reported, not run. Record executed, passed, failed, and
   skipped.
5. Security scan — the project's configured scanner in redacted or
   summary mode, interpreted per its documented exit-code contract.
   With no scanner configured, a pattern scan over the diff is a
   limited fallback: zero matches do not prove absence. Print file
   names and line numbers only, never the matched text — a match may
   be a real secret, and printing it copies it into the transcript
   and logs. A dedicated scanner is far more reliable.
6. Diff review — the diff against the intended base, including
   staged and unstaged changes in scope: unintended changes, missing
   error handling, edge cases.

## Verification report

One line per check, four states — PASS, FAIL, BLOCKED, NOT
APPLICABLE:

```text
Build:    PASS
Types:    PASS (0 errors)
Lint:     PASS (2 warnings)
Tests:    PASS (34/34, coverage 91%)
Security: PASS (0 issues)
Diff:     3 files changed
Overall:  READY for PR
```

A blocked or failed required check means NOT READY. Never report an
unexecuted required check as PASS, and never report a check that
could not run as zero matches — report NOT RUN and name the missing
prerequisite.

Target-environment acceptance is reported separately from local
checks: passing local checks, review, merge, or release does not
establish it. Record the environment, the evidence, and the next
permitted check or access dependency; for a local-only task, mark it
not applicable.

## Completion-gate rules

- Gate on deterministic, machine-verifiable facts — check exit
  statuses, the state read back — never on self-reported status.
- Heuristic signals (for example "skip tests for now", "pre-existing
  bug") warn but never block; heuristics false-positive.
- A gate blocks at most once per completion attempt: a condition the
  worker cannot fix (no access, a missing prerequisite) is reported
  as blocked with its recovery, never retried in a loop.
- The gate enforces the habit, not the quality of the work — content
  quality stays with review.
