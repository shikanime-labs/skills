---
name: sks-async
description:
  Use when splitting multi-unit work into parallel, isolated jj workspaces
  (depth-tree fan-out) and landing as independent plain `gh pr` merges.
version: 0.1.4
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - jj
      - workspaces
      - parallel
      - stacked-prs
      - gh-stack
      - delegation
      - github
    related_skills:
      - sks-dev
      - sks-pr
      - sks-context
platforms:
  - linux
  - macos
  - windows
---

# Parallel Streams

Decompose a multi-unit change into parallel, isolated streams; land each as an
independent PR or stacked chain. Distills unlazy depth-tree delegation fan-out
onto jj's commit DAG as plain `gh pr` merges. Core splitting component of
`sks-dev`.

Org specifics live in `references/`: `references/shikanime.md` when operating
in a shikanime org (co-author trailer, remote split);
`references/cloud-pi-native.md` when working in the cloud-pi-native/console
repository (French artifacts, co-author trailer, draft PRs with `Refs #N`).

## Plan lookup

Before working an item, read the `sks-plan` that produced it and use its unit
table and dates. The plan owns Start date and Target date; never replace them
with a guess. If no plan exists, say so and route the item back to `sks-plan`
before proceeding.

## When to Use

- Several units, some independent.
- Parallel agents (delegation fan-out) must not share a working copy.
- Shape: B needs A → depth (stack); C needs A AND B → join.

## Procedure

1. **Tree before work** — decompose vs issue ledger; record tree in plan/`todo`
   with leaf gates fixed BEFORE fan-out (contracts before delegation). With a
   harness kanban board, mirror the tree as cards — see *Board state*.

2. **Fan out** — ALWAYS a NEW jj workspace; never an existing one (default is
   for trunk observation). One workspace per unit, rooted at trunk; name
   `<repo-name>.<unit>` (repo-global, dot-qualified):

   ```bash
   jj workspace add ../<repo-name>.<unit> --name <repo-name>.<unit>
   ```

   New workspace's working copy is a child of `@`; for depth > 1 root with
   `jj new <parent>`.

3. **Work each stream** in its dir; commit per `sks-commit` — every commit
   carries the org co-author trailer (org value per
   `references/shikanime.md`):

   ```bash
   jj describe -m "<subject>" -m "<co-author trailer>"
   ```

4. **Land** (push to `origin`, PRs with `--head <org>:<branch>`; see
   `sks-dev`):
   - Independent unit → own bookmark + standalone PR (or single-member stack).

- Dependent chain → one bookmark per link; open each PR per `sks-pr` (body
  via `--body-file`, never inline `--body`), link the base-chained PRs into a
  native stack, then land the TOP link with
  `gh stack merge <top-pr> --yes --squash` — GitHub waterfalls every parent
  below in one action (see `sks-land`). Base chaining alone is not a stack.
- PR↔issue linkage and duplicate/stack checks belong to `sks-pr`;
  Development-link mechanics to `sks-pr-triage`.

5. **Verify bottom-up** — each leaf's checks run IN its workspace; dispatcher
   re-runs them (subagent self-reports aren't evidence). Retire with
   `jj workspace forget <name>`; refresh idle with `jj workspace update-stale`.

## Fan-out via delegation

Each child: workspace path, unit gates, commit shape (plain English + the org
co-author trailer). Parent re-verifies every gate via `terminal` in each
workspace before reporting done. Dispatch the harness delegation primitive
(mapping: `references/harness-delegation.md`): **one task per leaf**, the
goal carries the contract; never bundle two leaves (defeats isolation).
With a board, each child works its claimed card (the worker receives
`HERMES_KANBAN_TASK`) and the parent completes the card only after re-running
the leaf gate. Skeleton: `references/sks-async-delegate.md`.

## Board state

Mirror the fan-out tree onto the harness kanban board — the durable live
state — with one card per leaf
(`kanban_create(title, assignee, body, parents=[ids], priority,
skills=[...])`) and `kanban_link(parent, child)` edges reproducing the tree
exactly — depth (B needs A) and joins (C needs A AND B). The board is durable
across restarts; delegation fan-out is process-local, so the tree survives a
crash only if it lives on the board.

- Auto-promotion is the scheduler: a card waits in `todo` until every parent
  reaches `done`, flips to `ready` on its own, and the gateway dispatcher
  claims it and spawns the assigned profile in an isolated workspace.
- Each delegation child works its claimed card, sends
  `kanban_heartbeat(task)` on long units, and leaves durable notes with
  `kanban_comment`.
- The parent re-verifies each leaf gate before closing its card:
  `kanban_complete(summary, metadata)` with `changed_files`/`findings`; a
  stall is `kanban_block(kind=dependency|needs_input|capability|transient,
  reason)`. A child self-report is not proof.
- A leaf waiting on a time or an external event goes to `kanban_schedule`; it
  resumes on its own instead of being polled.
- Note retired workspaces in the card metadata when retiring streams.
- `kanban_list` / `kanban_show` show the tree's live shape.
- No kanban in the harness → keep the issue/`todo` ledger as the tree record.

## Verification

```bash
jj workspace list && jj log -r 'all()' --limit 20   # tree shape on screen
gh pr list --repo <org>/<repo> --state open          # PRs exist per leaf
```

DAG matches planned tree; every leaf has a PR linked to its issue; every gate
has in-workspace evidence. With a board, `kanban_show` each leaf card: `done`
with evidence metadata or `blocked` with a kind — the parent card completes
only after every leaf gate re-runs in the parent.

## See also

- `sks-dev` — parent; run its assumption-validation gate BEFORE
  fan-out.
- `sks-commit` / `sks-pr` — commit shape (co-author trailer) and PR linkage.
- `sks-report` — the end-of-loop block each child returns and the parent
  re-emits per unit.
- Harness kanban primitives (`kanban_create` / `kanban_link` /
  `kanban_complete` / `kanban_block` / `kanban_schedule`) — the durable board
  behind *Board state*; fall back to the issue/`todo` ledger when absent.
- Model, pitfalls, dispatch skeleton: `references/sks-async-delegate.md`.

## Cleanup

Resources one fan-out creates, and their removal. Run per
stream when its unit lands or is abandoned, and once more when
the whole wave closes.

### Stream workspaces

Each stream gets `jj workspace add ../<repo>.<unit>`.
`jj workspace forget <name>` removes the registration only —
the directory stays. Remove both:

```bash
jj workspace forget <repo>.<unit>
rm -rf ../<repo>.<unit>
```

Verify with `jj workspace list` before reporting the wave done; on a board,
record the retirement in the unit card's metadata.

### Stream bookmarks and sessions

Delete each unit bookmark (`jj bookmark delete <unit>`) once
its commit merged or was abandoned, per the landing rules.
Ended child sessions hold no on-disk state beyond the
workspace; a session still running is stopped, not deleted
around.
