---
name: sks-watch
description: >-
  Use when a PR, check run, or issue must be watched to a terminal state before
  the next act: one bounded script per watch, one line per state change,
  distinct exits for success, failure, and timeout.
version: 0.1.2
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on: []
  hermes:
    tags:
      - watch
      - landing
      - ci
    related_skills:
      - sks-land
      - sks-pr-ready
      - sks-converge
      - sks-maintenance
      - sks-harness
platforms:
  - linux
  - macos
  - windows
---

# Watch Patterns

## When to Use

- A pull request, check run, or issue must reach a terminal state
  before the next act — landing discharge, readiness flip, or
  reconciliation.
- A wait would otherwise be an unbounded or unlogged inline loop.
- A deployed surface must be verified after a release, a risky merge,
  or a dependency upgrade — see `## Deploy watch` below.

Not for the follow-up act itself — the runner skill owns that.

## Procedure

1. Pick the pattern from `references/patterns.md`; it names the flags
   and the runner that owns the discharge.
2. Run `python3 scripts/watch.py REPO --pr N --until MERGED` — or the
   workflow-run
   and issue variants — with the pattern's bounds.
3. On exit 0, discharge per the runner. On exit 1, route the failure
   per the pattern. On exit 2, re-arm with fresh eyes; never loop
   blind.

## Pattern table

| Pattern | Flags | Terminal | Runner |
| --- | --- | --- | --- |
| Merge watch | `--pr N --until MERGED` | merged | `sks-land` |
| Checks watch | `--run ID` | success or failure | `sks-pr-ready`, `sks-converge` |
| Queue watch | `--pr N` | merged | `sks-land` |
| Issue watch | `--issue N` | closed | the delegating skill |

## Deploy watch

CI green in the forge does not prove the live surface works. After a
release, a risky merge, or a dependency upgrade, verify the deployed
URLs, not the forge state: HTTP status, console errors, network
failures, performance against a pre-deploy baseline, key content,
static assets, and stream health. Read `references/deploy-watch.md`
for the check dimensions, the baseline/delta report shape, and the
threshold classes.

## Pitfalls

- **The joined-line gate.** A phrase wrapped across a line break is
  invisible to a single-line grep; watch proofs and content gates use
  the joined-line form.
- **Arm then watch.** Arm auto-merge before watching, or the watch
  burns its timeout on a PR the queue will never take.
- **Silent expiry.** A watch that ends without a terminal state is a
  timeout, exit 2 — report it, never treat silence as success.
- **Stale reads.** A state read from a stale checkout or a cached
  rollup is not the live state; the script reads `gh` fresh per poll.

## Verification

- `watch.py --help` exits 0 and names the three surfaces.
- Both manifests parse and list sks-watch exactly once; the README
  table carries the row.
- A timeout run exits 2; a merged PR exits 0.

## See also

- `sks-land` — the landing discharge after a merge watch.
- `sks-pr-ready` / `sks-converge` — readiness and reconciliation after
  a checks watch.
- `sks-maintenance` — post-merge validation loops.

## Execution ledger

Track the watch in the execution ledger: one entry per watched target,
marked complete only when the terminal state and the discharge are both
confirmed, and marked skipped with a reason when the watch does not
apply. Read `sks-task` for the ledger toolset of the harness in use.
