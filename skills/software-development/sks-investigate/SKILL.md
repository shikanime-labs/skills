---
name: sks-investigate
description: >-
  Use when investigating a bug, test failure, build break, or unexpected
  behavior — find root cause, form a hypothesis, and propose a solution, never
  apply the fix itself.
version: 0.3.2
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-doc
      - sks-plan
      - sks-task
  hermes:
    tags:
      - debugging
      - root-cause
      - investigation
      - reproduce
      - hypothesis
      - typescript
    related_skills:
      - sks-plan
      - sks-iterate
      - sks-doc
      - sks-review
      - sks-task
      - sks-delegate
      - sks-issue
      - sks-dev
      - sks-harness
platforms:
  - linux
  - macos
  - windows
---

# Root-Cause Investigation

One discipline, stated plainly: never propose a change you cannot explain.
Research the defect's origin, prove it with a command, form a hypothesis, and
_propose_ the solution — then hand the actual change to the fix skills. This
skill consolidates the debugging practice — the four-phase root-cause
cycle, isolated repro, and component-attribution fan-out — into a single
critical method, and flags where each step is commonly misapplied.

## Plan lookup

Before investigating an item, read the `sks-plan` that produced it and
use its unit table and dates. The plan owns Start date and Target date;
never replace them with a guess. If no plan exists, say so and route the
item back to `sks-plan` before proceeding.

## When to Use

- A test fails, build breaks, prod misbehaves, or behavior is unexpected.
- "Why does X fail" / "trace this error" / "something regressed".
- Especially under time pressure — guessing then is the most expensive path.

## Iron Law

```text
NO FIXES WITHOUT ROOT CAUSE.
THIS SKILL RESEARCHES AND PROPOSES. IT NEVER APPLIES A FIX.
```

The deliverable is a root-cause finding plus a proposed solution, recorded in
the linked issue's comments (issue-first). Containment that stops active damage
is a separate, explicitly-labeled act owned by the fix skills — never folded
silently into an investigation. Once the proposal is approved, hand the
fix to the standard workflow: `sks-plan` cuts it as a unit, `sks-iterate`
picks the board card, and `sks-dev` applies it as a reviewed change — never
straight to a fix branch from the investigation.

## The cycle is a fiction you keep anyway

The four phases — understand, isolate, hypothesize, propose — are taught in
order but never run in order. You oscillate: a hypothesis reveals you
misunderstood, so you re-understand; isolation surfaces a new theory. Hold the
phases as a checklist, not a pipeline. The only non-negotiable ordering: you
cannot declare a root cause before you have reproduced the failure on demand.

### 1. Understand — documented knowledge, observed vs expected, then reproduce

- Check the repo's canonical `docs/` first (`sks-doc`): technical docs,
  runbooks, and known cycles live there — exhaust documented knowledge before
  re-deriving. Follow the wiki index when one exists.
- State the contract: what should happen, what does, and the smallest delta
  between them.
- Reproduce consistently with the exact command (`pytest -q tests/test_x.py::t`,
  the precise build invocation). A bug you cannot reproduce on demand cannot be
  explained, only guessed at — and a guess is not a finding.
- Read the whole error: stack trace, line, exit status, the frames in order.
  Skimming the first line and guessing is the primary cause of wrong
  conclusions.

### 2. Isolate — the smallest unit that still fails

Two distinct moves; pick by what you suspect:

- **History bisection** when a previously-working thing broke: `git bisect` to
  pin the introducing change; `git log -p -S <symbol>` to watch a symbol
  evolve. Most "regressions" are dependency or config, not code — bisect
  the lockfile and the flag, not just the source.
- **Boundary logging** in multi-component systems (API → service → DB): add one
  log line per boundary to learn _where_ it breaks, then investigate only that
  component. Do not debug all components at once.

Critique: isolation is where people rush. "I'll just read the code" skips the
step that would have shown the failure is in the network layer, not the handler.

### 3. Hypothesize — one theory, tested minimally

- One theory at a time: "X because Y." Test it by changing exactly one variable
  in an isolated repro or spike — never in the production change. Confirmed →
  you have the root cause. Not → new theory; never stack fixes.
- **A config string found by grep is not itself evidence of a behavior.** An
  env value, a config field, a URL: open the CONSUMING object before forming
  the hypothesis — the live pod and its controller spec (does the variable
  even exist on the serving container?), which process reads it, and which
  commit introduced the line. A URL in an env var can be a browser-facing
  constraint (CORS origin, redirect URI) that must stay as-is; rewriting it
  in response produces a regression-shaped no-op fix and a retraction
  cascade across every artifact that cited the wrong attribution.
- Rule of three: three failed theories → STOP. The architecture, not the code,
  is the suspect. Talk to the user.
- **Do not fan out parallel hypotheses.** The defect is singular; dispatching
  agents to test competing theories of the same component wastes cycles and
  produces contradictory evidence. Fan-out is only correct for _attribution_ —
  when you know it fails somewhere across independent components and must learn
  which one (see Multi-component).
- **Generalize only from plural, live evidence.** One component's verdict is
  not the system's rule: before declaring a plane-wide or fleet-wide
  behavior, test at least one known-good AND one suspected-strict member of
  the class, against the CURRENT deployed state — a prior probe or rig
  result can predate the rollout it describes. Know each probe's validation
  limits before citing it (e.g. busybox `wget` skips certificate validation
  entirely and prints its own note saying so), and re-derive a verdict from
  evidence that actually exercises the claimed property. A conclusion does
  not survive a deployment change on authority; it survives by being
  re-checked.

### 4. Propose — root cause plus a concrete solution

- Write the finding: the root cause, the hypothesis that explains it, and the
  evidence (the repro that proves it).
- Propose the solution as a concrete plan: the single change at the source where
  all callers route through (not a guard in every caller), sketched as a diff or
  PR description. Note the regression test that would lock it shut.
- Pass the proposal through the laziest-fix-that-works ladder. When the
  root cause traces to over-engineering — speculative abstraction, dead
  flexibility, reinvented stdlib — let the delete/simplify list double as the
  fix plan.
- Record it in the linked issue. The proposal is verified when the repro
  confirms the theory and the proposed change addresses the source — not when
  code is merged. Hand off the application.

## Per-language minimal repro

Strip the surrounding app; keep only what manifests the failure. A small repro
beats a long stack trace.

- **TypeScript:** reproduce in the playground with only the types + the failing
  expression. Surface the type with `satisfies` / `as const`; let `strict` tell
  you where narrowing breaks. Assert the expected inference with `// ^?` or
  `expectTypeOf` from the test runner — the check fails loudly when the type
  drifts. Bisect config/version, not code: toggle `strict` flags one at a time;
  the failing flag is the clue.
- **Python:** reduce to a standalone module importing only the failing path;
  `assert` the observed vs expected at the boundary.
- **Build/CI:** reproduce with the exact failing command locally (same
  node/python version); most "CI-only" failures are version or cache drift, not
  logic.

Critique: a unit repro cannot surface concurrency, load, or integration-only
defects. If the failure only appears under real traffic, a minimal repro is the
wrong tool — capture the live trace and isolate from there.

## Multi-component attribution

For a system with several moving parts, dispatch one delegated agent per
_component boundary_ (delegation mapping:
`sks-task/references/fan-out.md`; carrying the Phase-1 contract:
observed vs expected, the exact failure) and converge on the failing
component. Same isolation discipline
as the parallel-implementation skills, applied to a trace instead of parallel
work. Stop fanning out the moment one component is implicated — then switch to
single-threaded hypothesis testing inside it.

## State-interaction audit

A touchpoint whose every function works individually can still do nothing: a
later call silently resets an earlier one's state, and every per-function
check passes. When systematic checks find no bug but users report a broken
control, or a refactor touched shared state, re-reading the code will not
find it — trace the full state-change sequence instead. Read
`references/state-interaction-audit.md` when auditing a user-facing
touchpoint end to end.

## Known cycles (reuse before re-deriving)

Recurring patterns from past investigations — recognize the signature, then
propose the known resolution; do not re-debug from zero. When an investigation
surfaces a new recurring pattern, record it in the repo's canonical `docs/`
page (`sks-doc`) and link the wiki index to it, so the next investigation starts
from documented knowledge, not a cold read.

- **Verify-after-write.** Any file edit can report success without landing on
  disk (large file, many prior edits, fuzzy match). Read back and assert the new
  string is present; if absent, rewrite via an explicit replace with a verify
  read-back.
- **Split layers first.** When a multi-component system fails, separate host
  reachability from pod/workload reachability; read the earliest fatal log —
  later failures are downstream symptoms of the first. Don't reset a system
  because an add-on retried on a separate fault.
- **Eager-import resolution.** A module-load resolve failure means runtime
  depends on package resolution too early. Fix with explicit workspace deps +
  lazy dynamic import from a fixed allowlist, not install flags or concurrency
  tweaks.
- **E2E race selectors.** A row click before data arrives hits a placeholder,
  then "element not found" on the detail heading. Wait for a stable data row and
  visibility before clicking; keep the fix scoped to the shared root cause.
- **Agent-run failure — capture before retry.** When the failing thing is the
  agent run itself — looping on the same tool, drifting off task, burning
  tokens with no progress: record the goal, the last successful step, the
  last failed command, the repeated pattern, and the environment
  assumptions (cwd, branch, service state) before any retry; classify
  deterministic vs transient and logic / state / environment / policy; take
  the smallest reversible action that tests the diagnosis; close with the
  pattern, the root cause, the recovery action, and the evidence — never
  "I fixed it" alone.

Route each phase decision through the compact tree in
`references/investigation-decision.md` before improvising.

## Pitfalls

- Exit code 137 (OOM) looks like a build error but is a resource ceiling — raise
  `NODE_OPTIONS=--max-old-space-size=4096`, not a code change.
- "Simple" bugs have root causes too; the process is fast for them, so skipping
  it buys nothing.
- Trusting a doc's claim about the code without verifying it is how drift ships.
- A symptom patch worn as a root-cause finding is the most expensive mistake: it
  hides the real defect and makes the next failure harder.
- Parallel hypothesis testing of one component is not diligence — it is thrash.
- Applying the fix inside an investigation breaks the issue-first handoff and
  leaves no reviewable proposal.

## Verification

```bash
echo "investigation complete: root cause + hypothesis + proposed fix" \
  "recorded in the linked issue"
# proof = the exact repro command that demonstrates the failure on demand
```

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-doc` — the per-repo canonical docs read first in phase 1 and updated
  with new known cycles, with the wiki index linking to them.
- `sks-review` — the review gate enforces the same root-cause discipline on
  incoming PRs.
- `sks-task` — the isolation pattern, for parallel implementation rather than
  parallel debugging.
- `sks-delegate` — canonical single-worktree isolation recipe before a fix.
- `sks-gist` — publish a verified probe script or recovery sequence for reuse
  instead of letting it die in the transcript.
- `sks-tldr` — the end-of-loop block the finding and proposal fill.
- `sks-plan` / `sks-iterate` / `sks-dev` — the standard workflow an
  approved proposal enters: planned as a unit, picked from the board,
  applied as a reviewed change.
- `docs/agent-workflow.md` — the family map the handoff plugs into.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-task` for the ledger toolset of the harness in use.
