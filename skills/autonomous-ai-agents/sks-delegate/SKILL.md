---
name: sks-delegate
description: >-
  Use when isolating one unit of work in a fresh git worktree — the mandatory
  entry to implementation for every unit, so concurrent WIP never folds in and
  branches/pushes stay scoped.
version: 0.6.1
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: transient
    depends_on:
      - sks-commit
      - sks-gc
      - sks-plan
      - sks-pr
      - sks-project
      - sks-task
  hermes:
    tags:
      - git
      - worktree
      - isolation
    related_skills:
      - sks-dev
      - sks-task
      - sks-commit
      - sks-pr
      - sks-gc
      - sks-harness
      - sks-plan
      - sks-project
platforms:
  - linux
  - macos
  - windows
---

# Stack Isolation

Open a fresh `git` worktree for ONE unit of work. This is **mandatory for every
implementation unit** — not only when WIP is present — so an in-flight working
folder (full of other editors' WIP you must not touch) never folds your change
into the wrong commit, and so the working surface is always isolated and
reproducible. This is the single-stream primitive behind `sks-task`'s per-unit
fan-out and the isolation lane of `sks-dev`.

Org specifics live in `references/`: `references/shikanime.md` when operating
in a shikanime org (repo layout, co-author trailer);
`references/cloud-pi-native.md` when working in the cloud-pi-native/console
repository (checkout path, French artifacts, `Refs #N`).

## Mandatory

Every implementation unit runs in a fresh `git` worktree created by this skill
— never in the cloned checkout. `sks-dev` inherits this requirement; the
checkout is a read-only reference surface. A unit that skips `sks-delegate`
has not entered the dev loop.

## Plan lookup

Before working an item, read the `sks-plan` that produced it and use its unit
table and dates. The plan owns Start date and Target date; never replace them
with a guess. If no plan exists, say so and route the item back to `sks-plan`
before proceeding.

## When to Use

Transient: `sks-dev` and the other unit skills load it as a step. A user asks
for the change, not for this skill.

- Every implementation unit of the target org — even on a clean checkout. This
  is not an
  isolation escape hatch for WIP; it is the default working surface (Phase 3 of
  `sks-dev`). The cloned checkout is never where edits are made.
- A checkout holding concurrent uncommitted WIP you must not lose or mix.
- One unit only — for N parallel units, use `sks-task`.

## Durable escalation: harness board

The default path stays the lightweight in-process delegation: this session
opens the worktree, works the unit, reports back. Escalate to the harness
work board — a durable work queue that survives restarts while in-process
delegation does not — when the unit must outlive the current session, needs
an audit trail, or belongs to a different profile.

- Create the card with the full delegation contract in the body; read `sks-task`
  for the create/link/heartbeat/comment primitives. Board auto-promotion and
  dispatcher mechanics: `sks-task` `references/hermes.md`; the
  dispatcher's isolated worktree is where this skill's git recipe runs.
- The worker receives the harness task pointer naming its claimed card and
  closes or stalls it with the board primitives in `sks-task`.
- The delegator verifies the card's completion metadata against the real
  artifacts before closing the card; the child's self-report is not proof.
- When the harness has no board, degrade gracefully: keep the in-process
  delegation and the existing ledger.

## Procedure

Track the unit in the execution ledger: one entry per isolation unit, marked
complete only when the unit's gates have passed and been re-read, and marked
skipped when a phase does not apply — the ledger is the execution record; status
prose only reports outcomes. Read `sks-task` for the ledger toolset of the
harness in use.

0. Durable escalation check. If the unit must survive the current session
   or needs an audit trail, create the board card with the contract in the
   body first (see Durable escalation) — the dispatcher then runs this
   procedure in a fresh isolated worktree instead of this session.

1. Snapshot any WIP you must preserve outside the isolation dir, then open
   the worktree off a clean rev:

   ```bash
   cd <repo checkout>   # org path layout per references/shikanime.md
   mkdir -p /tmp/wip-isolate
   for f in <WIP files>; do
     cp "$f" "/tmp/wip-isolate/$(echo "$f" | tr '/' '__')"
   done
   git worktree add ../<repo>.<unit> -b <unit> origin/main
   cd ../<repo>.<unit>
   ```

   `<unit>` is a short slug for this work — `fix`, `feat-x`. Prefer this over
   `git restore`/`git rebase -i` to peel subsets — those can drop the sibling
   WIP. `scripts/git_dev_workflow.py` wraps worktree open, branch
   creation/push, and push verification for these steps.

2. Copy in ONLY your change files, then commit per `sks-commit` — org
   co-author trailer, value per `references/shikanime.md`. Git does not
   auto-snapshot: `git add` every file you touched, brand-new files
   included, then commit explicitly; recovery recipes live in `sks-dev`
   `references/git-recovery.md`. Name the commit:

   ```bash
   git add <files>
   git commit -s -m "<subject>" -m "<co-author trailer>"
   ```

   Isolation created = the unit is being worked: set the issue's board card
   to `In progress` (`sks-project`) right after this step.

3. Push the branch: `-u` sets the upstream in the same call. Push
   under the agent account, never the approver's: the credential helper
   follows the keyring's active account, which sibling sessions flip, and
   an approver-token push poisons the push-actor set under
   `require_last_push_approval`.

   ```bash
   GH_TOKEN=$(gh auth token --user <agent account>) \
     git push -u origin <branch>
   ```

   When the PR opens in the same step, `sks-harness`
   `scripts/push.py --push-as <agent account>` pushes the branch and opens
   the PR under that one identity instead.

4. Hand off to `sks-pr` to open the PR and run its duplicate/stack check.
   Do NOT merge here.

## Context retrieval across passes

A delegated unit rarely knows up front which files it needs. Do not
send everything (context limits) or nothing (missing critical
context) — retrieve in bounded passes:

1. Start broad: one intent-level search over the repo — the unit's
   keywords and the likely paths.
2. Evaluate: which files are directly relevant, which hold related
   patterns, which are noise — and name the context still missing.
3. Refine: re-search with the codebase's own terminology (the first
   pass usually reveals it — a "rate limit" unit may live in code
   that says "throttle"), the paths the first pass exposed, and
   exclusions for confirmed-irrelevant paths.
4. Repeat at most about three cycles, then proceed with the best
   context found.

Stop at "good enough": a few high-relevance files beat many mediocre
ones, and a low-relevance file will not become relevant.

## Pitfalls

- `git worktree add` without a start point bases the new worktree on the
  current HEAD, possibly dirty — always pass `origin/main` so the worktree
  forks from the remote tip, never stale local main.
- The new dir (`../<repo>.<unit>`) is a SIBLING of the repo root, not inside it;
  `sks-gc` reclaims it after landing.
- Don't `rm -rf` the isolation dir while it holds uncommitted work — that is WIP
  loss. Retire via `sks-gc`.
- The PR-open call failing with "a pull request already exists" on your head
  branch is not an error to work around: your push already stacked onto that
  PR. Verify the PR's head equals your local HEAD — the read lives in
  `references/github.md` — then document the delta in a PR comment instead
  of opening a duplicate.
- Unit targeting an in-flight PR, not a fresh branch: check the PR's branch
  out in the worktree — `git worktree add ../<repo>.<unit> <pr-branch>` —
  commit on top, then `git push origin <pr-branch>` — a fast-forward ride on
  the existing PR; never open a duplicate PR. Read target files at the PR
  head; they may diverge from main.
- Validate GitHub issue-form YAML with the repo's own toolchain instead of
  hunting for a Python yaml module: `node -e` + `require.resolve('js-yaml',
  { paths: ['./node_modules/.pnpm/node_modules'] })` in a pnpm monorepo.

## Verification

```bash
git worktree list                       # new <repo>.<unit> present, clean
git status && git branch --show-current
# after the PR step, the PR's state and head read back from
# references/github.md
```

For a board-delegated unit, read the card's state and verify its completion
metadata (`changed_files`/`findings`) against the real artifacts before
closing it — a child self-report is not proof. Board read primitive:
`sks-task`, whose reference for the harness in use carries it.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-dev` — full loop; this skill is its stack isolation lane.
- `sks-task` — fan-out; each stream uses this same worktree recipe.
- `sks-adversarial` — disposable sandbox; composes this skill + `sks-task`.
- `sks-investigate` — root-cause discipline; use before isolating a fix.
- `sks-pr` — open the PR from the pushed branch.
- `sks-pr-ready` — flip that PR from draft to ready once its gates pass.
- `sks-gc` — reclaim the worktree/branch once landed.
- Harness board primitives — the durable escalation path above; the board
  survives restarts, in-process delegation does not.

## Cleanup

Resources one delegated unit creates, and their removal. Run
after the unit lands or is abandoned.

### Worktree directory

`git worktree add ../<repo>.<unit>` creates the directory and
registers the worktree. Retire the unit through `sks-gc`. Escape
hatch when `sks-gc` is unavailable: `git worktree remove` drops the
registration and the directory, but the branch survives — delete it too:

```bash
git worktree remove ../<repo>.<unit>
git branch -D <unit>
```

Verify with `git worktree list`: the unit name must be gone.

### Branch

The unit branch is a local pointer until pushed. Delete it
with `git branch -D <unit>` once its commit is merged or
abandoned. A pushed branch is deleted only per the landing
rules in `sks-land` — never on cleanup instinct.
