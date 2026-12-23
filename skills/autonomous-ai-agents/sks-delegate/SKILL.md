---
name: sks-delegate
description: >-
  Use when isolating one unit of work in a fresh jj workspace — the mandatory
  entry to implementation for every unit, so concurrent WIP never folds in and
  bookmarks/pushes stay scoped.
version: 0.6.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - jj
      - workspace
      - isolation
    related_skills:
      - sks-dev
      - sks-task
      - sks-commit
      - sks-pr
      - sks-gc
      - sks-harness
platforms:
  - linux
  - macos
  - windows
---

# Stack Isolation

Open a fresh `jj` workspace for ONE unit of work. This is **mandatory for every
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

Every implementation unit runs in a fresh `jj` workspace created by this skill —
never in the cloned checkout. `sks-dev` inherits this requirement; the
checkout is a read-only reference surface. A unit that skips `sks-delegate`
has not entered the dev loop.

## Plan lookup

Before working an item, read the `sks-plan` that produced it and use its unit
table and dates. The plan owns Start date and Target date; never replace them
with a guess. If no plan exists, say so and route the item back to `sks-plan`
before proceeding.

## When to Use

- Every implementation unit of the target org — even on a clean checkout. This
  is not an
  isolation escape hatch for WIP; it is the default working surface (Phase 3 of
  `sks-dev`). The cloned checkout is never where edits are made.
- A checkout holding concurrent uncommitted WIP you must not lose or mix.
- One unit only — for N parallel units, use `sks-task`.

## Durable escalation: harness board

The default path stays the lightweight in-process delegation: this session
opens the workspace, works the unit, reports back. Escalate to the harness
work board — a durable work queue that survives restarts while in-process
delegation does not — when the unit must outlive the current session, needs
an audit trail, or belongs to a different profile.

- Create the card with the full delegation contract in the body; read `sks-task`
  for the create/link/heartbeat/comment primitives. Board auto-promotion and
  dispatcher mechanics: `sks-task` `references/hermes.md`; the
  dispatcher's isolated workspace is where this skill's jj recipe runs.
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
   procedure in a fresh isolated workspace instead of this session.

1. Snapshot any WIP you must preserve (outside the isolation dir), then open
   the workspace off a clean rev:

   ```bash
   cd <repo checkout>   # org path layout per references/shikanime.md
   mkdir -p /tmp/wip-isolate
   for f in <WIP files>; do
     cp "$f" "/tmp/wip-isolate/$(echo "$f" | tr '/' '__')"
   done
   jj workspace add ../<repo>.<unit> -r 'main@origin' && cd ../<repo>.<unit>
   ```

   `<unit>` is a short slug for this work (`fix`, `feat-x`). Prefer this over
   `jj restore`/`jj split` to peel subsets — those can drop the sibling WIP.
   `scripts/jj_dev_workflow.py` wraps workspace open, bookmark
   track/push, and push verification for these steps.

2. Copy in ONLY your change files, then commit per `sks-commit` (org
   co-author trailer — value per `references/shikanime.md`). Current jj has
   no `add` subcommand: edited files already tracked in the parent
   auto-snapshot into `@`; `jj file track <path>` for brand-new files
   (`sks-dev` `references/jj-recovery.md`). Name the change:

   ```bash
   jj file track <new files>   # only if not already tracked
   jj describe -m "<subject>" -m "<co-author trailer>"
   ```

   Isolation created = the unit is being worked: set the issue's board card
   to `In progress` (`sks-project`) right after this step.

3. Bookmark + push (jj does not auto-track — `track` is mandatory). Push
   under the agent account, never the approver's: the credential helper
   follows the keyring's active account, which sibling sessions flip, and
   an approver-token push poisons the push-actor set under
   `require_last_push_approval`.

   ```bash
   jj bookmark create <branch> -r @
   jj bookmark track <branch> --remote=origin
   GH_TOKEN=$(gh auth token --user <agent account>) \
     jj git push --remote origin -b <branch>
   ```

   When the PR opens in the same step, `sks-harness`
   `scripts/push.py --push-as <agent account>` pushes the branch and opens
   the PR under that one identity instead.

4. Hand off to `sks-pr` to open the PR and run its duplicate/stack check.
   Do NOT merge here.

## Pitfalls

- `jj workspace add` without `-r` parents the new workspace on the current `@`
  (possibly dirty) — always pin `-r 'main@origin'` so the workspace forks from
  the remote tip, never stale local main.
- Forgetting `jj bookmark track` makes `jj git push` reject the bookmark.
- The new dir (`../<repo>.<unit>`) is a SIBLING of the repo root, not inside it;
  `sks-gc` reclaims it after landing.
- Don't `rm -rf` the isolation dir while it holds uncommitted work — that is WIP
  loss. Retire via `sks-gc`.
- The PR-open call failing with "a pull request already exists" on your head
  bookmark is not an error to work around: your push already stacked onto that
  PR. Verify the PR's head equals local `@` (the read lives in
  `references/github.md`), then document the delta in a PR comment instead
  of opening a duplicate.
- `git show`/`git ls-remote <remote>` fail in jj workspaces (git CLI does not
  see jj remotes or the shared store). Use `jj file show -r <commit> <path>`
  for file content and `git ls-remote <repo-url>` for push verification.
- Unit targeting an in-flight PR (not a fresh branch): pin the workspace to
  the PR's bookmark (`jj workspace add ../<repo>.<unit> -r <pr-branch>`),
  commit on top, then `jj bookmark move <pr-branch> --to @-` + push — a
  fast-forward ride on the existing PR; never open a duplicate PR. Read
  target files at the PR head (they may diverge from main).
- Validate GitHub issue-form YAML with the repo's own toolchain instead of
  hunting for a Python yaml module: `node -e` + `require.resolve('js-yaml',
  { paths: ['./node_modules/.pnpm/node_modules'] })` in a pnpm monorepo.

## Verification

```bash
jj workspace list                       # new <repo>.<unit> present, clean
jj status && jj log -r @ -T 'bookmarks'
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
- `sks-task` — fan-out; each stream uses this same workspace recipe.
- `sks-adversarial` — disposable sandbox; composes this skill + `sks-task`.
- `sks-investigate` — root-cause discipline; use before isolating a fix.
- `sks-pr` — open the PR from the pushed bookmark.
- `sks-pr-ready` — flip that PR from draft to ready once its gates pass.
- `sks-gc` — reclaim the workspace/bookmark once landed.
- Harness board primitives — the durable escalation path above; the board
  survives restarts, in-process delegation does not.

## Cleanup

Resources one delegated unit creates, and their removal. Run
after the unit lands or is abandoned.

### Workspace directory

`jj workspace add ../<repo>.<unit>` creates the directory and
registers the workspace. Retire the unit through `sks-gc`. Escape
hatch when `sks-gc` is unavailable: `jj workspace forget <name>`
removes the registration only — the directory stays; remove both:

```bash
jj workspace forget <repo>.<unit>
rm -rf ../<repo>.<unit>
```

Verify with `jj workspace list`: the unit name must be gone.

### Bookmark

The unit bookmark is a local pointer until pushed. Delete it
with `jj bookmark delete <unit>` once its commit is merged or
abandoned. A pushed branch is deleted only per the landing
rules in `sks-land` — never on cleanup instinct.
