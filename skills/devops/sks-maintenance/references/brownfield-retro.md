# Inherited-codebase retrospective: the gap register

## Contents

- [Slice-first](#slice-first)
- [Artifacts](#artifacts)
- [Phases](#phases)
- [Register format](#register-format)
- [Resuming mid-stream](#resuming-mid-stream)
- [Anti-patterns](#anti-patterns)

Load this reference when picking up a retrospective of an inherited
codebase — including mid-stream (`SKILL.md`, "Inherited-codebase
retrospective"). It carries the artifact layout, the four axes, the
register format, and the resumption rules.

## Slice-first

No whole-repo onboarding before the retro is useful. Pick the entry
point from what the operator cares about today:

| Signal                      | Slice                                      |
| --------------------------- | ------------------------------------------ |
| A named directory or module | that path plus its direct callers         |
| A feature or user flow      | the files that implement it               |
| A bug or incident           | the code that produced it + one call level |
| A dependency or tech choice | everything that touches it                |
| Nothing named               | the 2-3 hottest paths by churn; propose, let the operator pick |

Budget the slice at roughly 15 files or 2,000 lines. A bigger pick is
cut into named sub-slices, each its own row of work — a slice too big
to audit in one session is a slice that never finishes.

## Artifacts

All artifacts live inside the audited project, one directory per
slice:

| File                   | Purpose                                              |
| ---------------------- | ---------------------------------------------------- |
| `gap-register.md`      | the state machine: perimeter, current phase, rows. The only file required to resume |
| `baseline-audit.md`    | the present-state findings and snapshot             |
| `reconstructed-spec.md`| what the code actually does today (requirements + invariants) |
| `target-design.md`     | target shape for the slice and the fix sequence     |

The register is the durable state, not the conversation; every phase
is re-enterable from it.

## Phases

0. **Pick the slice** and record the perimeter first: paths in
   scope, entry points, callers, blast radius. Keep a current-phase
   marker beside it and advance it as phases complete.

1. **Audit the present state** with evidence — recon the stack, run
   the reviewers that match it, snapshot tests/CI/lint status and
   the TODO inventory. Every finding carries a file:line pointer.
   Do not fix anything yet: findings fixed mid-audit corrupt the
   baseline.

2. **Reconstruct backwards** from the present to the decisions that
   produced it: history archaeology on the perimeter (age, authors,
   cadence; the largest and most-reverted commits; churn hotspots;
   dead ends), and a decision inventory — stack, data model,
   boundaries, error strategy. Every decision with no written record
   is itself a gap; record it, do not silently backfill it here.

3. **Convert to register rows** on four axes:

   | Axis             | Question                                              |
   | ---------------- | ----------------------------------------------------- |
   | Thinking         | decided but never recorded; invariants only in code  |
   | Coding practice  | where the code diverges from how the org would write it |
   | Missing features | a day-one build's basics the slice never got (input validation, observability, idempotency, migrations + rollback, CI gates) |
   | Technology       | is the chosen tech fighting the codebase — outdated, duplicated, risky |

4. **Triage and sequence**: every row becomes fix-forward, rewrite,
   or leave-documented; a wont-fix without a recorded reason
   reopens the gap. Backfill undocumented decisions as reconstructed
   records — marked reconstructed, dated at the retro, never
   presented as written at decision time. Sequence P0 first,
   interleaving quick wins with larger repairs.

5. **Execute forward** through the standard loop, one row per
   session as a baseline pace: scope the row, test-first per
   `sks-dev` (for a legacy gap the first test usually encodes the
   missing invariant), implement, review, commit, PR, land, then
   mark the row done. The register status updates as rows close.

6. **Close by re-auditing** the same perimeter, diffing against the
   baseline, and verifying the gaps claimed closed stay closed.
   Record the delta in the register. Anything resurfaced becomes a
   new row — the register is a loop, not a one-shot.

## Register format

| ID    | Axis     | Gap                       | Evidence            | Forward fix           | Sev | Effort | Status |
| ----- | -------- | ------------------------- | ------------------- | --------------------- | --- | ------ | ------ |
| G-001 | practice | errors swallowed in retry | src/api/retry.ts:42 | propagate at boundary | P1  | S      | open   |

- Severity: P0 security exposure or data loss, P1 correctness,
  P2 practice and observability, P3 selection and cleanup.
- Effort: S under a session, M a few sessions, L needs its own plan.
- Status: open, in-progress, done, wont-fix.
- Every row needs an evidence pointer. A gap you cannot point at is
  an opinion.

## Resuming mid-stream

Read the register first:

- A row in-progress → finish that row (phase 5).
- All rows closed → phase 6.
- Rows open, none in progress → the phase marker says where.
- No register but a baseline audit exists → phase 2.
- No artifacts → phase 0 with the operator.

## Anti-patterns

- Auditing the whole repo before any slice.
- Fixing code during the audit phases.
- Register rows without evidence pointers.
- A wont-fix without a recorded reason.
- Backfilled records presented as contemporaneous.
- Skipping the closure re-audit: closure is verified, not declared.
