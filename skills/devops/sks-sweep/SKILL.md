---
name: sks-sweep
description: >-
  Use when running or authoring a sweep — cron fleet audits, repo hygiene,
  notification scans: the silent-when-green contract, two-pass applies, and the
  traps that silently zero a sweep.
version: 0.2.1
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - sweep
      - audit
      - cron
      - kanban
      - automation
    related_skills:
      - sks-schedule
      - sks-gc
      - sks-audit
platforms:
  - linux
---

# Sweeps

A sweep is a scheduled read-only discovery pass: enumerate concrete
work units, deliver only exceptions, enqueue one kanban card per unit
for the humans who decide. Domain skills own what counts as a finding
(`sks-audit`, `sks-gc`, `sks-triage` and its notification-sweep
reference); this skill owns
how a sweep runs, reports, and applies — and the runtime traps that
make a sweep report success while finding nothing.

## Mental models

1. Silent when green. A healthy sweep delivers nothing. Findings
   print; failures print too — a missing interpreter produces an error
   message, not empty output, so a wrapper that only reports "no
   output" turns every failure into silence.
2. Enumerate, enqueue, deliver counts. Units carry a stable
   identity (`<job or object id>` plus drift kind); each becomes one
   kanban card keyed for dedupe; the run closes with counts — found,
   enqueued, deduped, deferred.
3. Two-pass apply. A destructive sweep classifies on run N as a
   dry-run and re-validates before applying on run N+1: the world
   moved between runs, and a cron has no reviewer.
4. Re-measure before acting. Daily sweeps churn the fleet
   continuously; a stale roster overcounts. Act on what the fresh
   pass returns, never on the issue body's list.
5. Budget the pass. Check `/rate_limit` before bulk API sweeps,
   pace calls, and wrap flaky calls in retry-with-backoff — a
   single-pass result with SCANERR lines is not a result.
6. Evidence before action. An inventory sweep reads the live surface
   before theorizing and cites a proof path per claim — a config
   entry that references a tool is not proof the tool works.

Track the sweep in the execution ledger: one entry per host/service swept,
marked complete only when that unit's pass has run and its counts (found,
enqueued, deduped) have been delivered, and marked skipped with a reason when a
unit is out of scope for this run — the ledger is the execution record; status
prose only reports outcomes. Read `sks-task` for the ledger toolset of the
harness in use.

## Match table

| Trigger | Topic file |
| --- | --- |
| Auditing the cron fleet (store drift, naming, toolsets) | `references/cron-fleet.md` |
| Auditing what automation is live, broken, redundant, or missing before fixing anything | `references/automation-inventory.md` |
| A destructive sweep that applies (delete branches, remove jobs) | `references/apply-pattern.md` |
| A sweep silently reports nothing, or the cron runtime fights the script | `references/sweep-scripting.md` |
| At-rest sops integrity: plaintext secret-shaped values in `.enc.` files | `references/sops-integrity.md` |

Load the matched topic file and apply its rules; several rows may
match a destructive cron sweep — read both.

Don't use for: the domain judgment inside a sweep (what a finding
means, whether a branch is stale) — the audit and GC skills own that.
This skill is the recipe, not the palate.

## Verification

- Green run: silent (no delivery). Forced failure: the FAILED line
  prints — hand-run the wrapper once with a broken interpreter path.
- Every unit enqueued carries a stable idempotency key; a re-run
  dedupes instead of spawning twins.
- Counts delivered: units found, cards created, cards deduped, cards
  deferred at the admission limit.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-schedule` — owns cron job creation, naming, and idempotency keys.
- `sks-gc` — owns what makes a branch/worktree garbage.
- `sks-audit` — owns the fleet-health finding surfaces.
- `sks-triage` `references/notification-sweep.md` — owns the GitHub
  notification sweep.
