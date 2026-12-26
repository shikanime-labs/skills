---
name: sks-adversarial
description: >-
  Use when probing uncertain results in a disposable sandbox — large
  investigation, development, debugging, testing, UAT, white-room, or data
  validation before promoting a change.
version: 0.2.2
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-delegate
      - sks-gc
      - sks-investigate
      - sks-task
  hermes:
    tags:
      - adversarial
      - sandbox
      - probe
      - validation
      - git
    related_skills:
      - sks-delegate
      - sks-task
      - sks-investigate
      - sks-review
      - sks-gc
      - sks-harness
platforms:
  - linux
  - macos
  - windows
---

# Adversarial Probing

Try a change where failure costs nothing. This skill builds a disposable
sandbox around an uncertain result and promotes only what survives. It composes
`sks-delegate`, `sks-task`, and `sks-investigate`; it adds only the sandbox
shape and the promote-or-discard decision. It does NOT replace those skills.

For org specifics, read
`sks-harness` `references/shikanime.md` when operating in shikanime repos.

## When to Use

- A result is uncertain and the cost of being wrong is high (data loss, prod
  break, silent corruption).
- "Spike this", "validate in a throwaway branch", "white-room test the fix",
  "UAT the change in isolation", "probe the data before trusting it".
- The probe may fork several independent trials — use `sks-task` to fan them
  out.

## When NOT to Use

- One clean change with a known shape: use `sks-delegate` alone.
- You need the root cause, not a trial: use `sks-investigate` (it proposes,
  never applies). This skill may run a trial; keep the two separate.
- A finished change awaiting review: use `sks-review`.

## Procedure

Track the run in the execution ledger: one entry per probe (one per trial when
`sks-task` fans the run out), marked complete only when the promote-or-discard
verdict is recorded with its evidence, and marked skipped when a probe shape
does not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-task` for the ledger toolset of the harness in use.

1. Decide the sandbox shape before opening anything:

   - Single trial, one hypothesis: one `sks-delegate` worktree.
   - N independent trials, or trials that must run in parallel: one worktree
     per trial via `sks-task` (fan-out).
   - Known reproduction + unknown fix: `sks-investigate` first, then isolate
     the candidate fix into its own worktree.

2. Open the sandbox with the chosen primitive — never the main checkout:

   - One unit: `sks-delegate` (fresh worktree based on `origin/main`).
   - Many units: `sks-task` (one worktree per leaf, dot-qualified name
     `<repo>.<trial>`).

3. Run the probe against a pre-defined eval: the pass/fail criteria
   written before the sandbox opens, graded by a deterministic check
   (test, build, exit code) first — a model, rule, or human grader only
   for output no code check can judge. A trial that cannot be repeated
   on demand is not evidence — keep the exact command that proves the
   result. A trial repeated for reliability reports pass@k — successes
   within k attempts — and a critical path demands all-k. When the probe
   compares candidates head-to-head, both run on the same pinned
   baseline for repeated trials, and the report carries pass rate, cost,
   time, and consistency — never an impression.

4. Decide: promote or discard.

   - Promote — the trial produced a result worth keeping: hand it to
     `sks-dev` (issue, commit, then PR). Treat the sandbox commit as a
     seed, not the deliverable; open a proper change with its own ledger.
   - Discard — the trial was inconclusive or wrong: drop it. Reclaim the
     worktree and branch with `sks-gc`. Never merge a sandbox into a real
     branch un-reviewed.

5. Record uncertain-result findings (the repro, the outcome, the
   promote/discard call) in the linked issue's comments, not in the sandbox
   commit message.

The sandbox is burnable by design — losing a discarded one is free; an
uncommitted real change is not. Commit or `git commit --amend` first, then
reclaim via `sks-gc`.

## Pitfalls

- Promoting a sandbox as-is skips the issue-first ledger and review gate; the
  sandbox is a trial, not an approved change.
- A discarded worktree with uncommitted work must not be reclaimed by `sks-gc`
  — that is silent WIP loss; commit or stash first.
- Trials sharing a baseline are not independent — root them at one rev, then
  stop one trial's edits leaking into another.
- **The sandbox is the write boundary.** A probe writes nothing outside
  its workspace, and a destructive command — force push, hard reset,
  drop or delete, publish — is never run unattended inside it: stop,
  state what the command does, and get confirmation first.

## Verification

```bash
git worktree list                      # sandbox present, clean
git status && git branch --show-current
# promotion path: the PR's state and head read back from
#   references/github.md
# discard path:   sks-gc reclaimed the worktree + branch
```

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-delegate` — the single-worktree primitive for one trial.
- `sks-task` — fan-out; one worktree per trial when trials run in parallel.
- `sks-investigate` — root-cause discipline; use before isolating a fix.
- `sks-review` — the review gate a promoted change must still pass.
- `sks-gc` — reclaim the sandbox once the trial is done.
- `sks-gist` — publish a probe that survived as a reusable artifact.

## Cleanup

Resources one probe creates, and their removal. Probes run in
disposable worktrees on purpose; the worktree is garbage the
moment the verdict is recorded.

### Probe worktree

Units run via the `sks-delegate` pattern — a fresh worktree based on
`origin/main`. Reclaim the worktree and branch through `sks-gc`. Escape
hatch when `sks-gc` is unavailable: `git worktree remove` takes the
directory with it; the branch survives — delete it too:

```bash
git worktree remove <probe-dir>
git branch -D <unit>
```

### Seeded artifacts

A probe that seeds files, pods, or other objects enumerates
them in its ledger before running. Delete exactly those after
the verdict, and verify each is gone. Anything the probe did
not seed is not the probe's to remove.
