---
name: sks-async
description:
  Use when splitting multi-unit work into parallel, isolated jj workspaces
  (depth-tree fan-out) and landing as independent plain `gh pr` merges.
version: 0.1.5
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

## Model: work is a DAG, jj executes it

- **Fan-out** — N children of one trunk commit = parallel independent units.
- **Depth** — child of a child = dependent unit; each root-to-leaf chain is a
  DEPENDENT CHAIN, each link its own PR (land the top link; GitHub
  waterfalls every parent in one stack merge).
- **Join** — `jj new <a> <b>` (multiple parents) = depends on several units;
  lands after them.
- **Isolation** — each stream in its OWN jj workspace (separate working copy +
  working-copy commit, same repo/graph). No contention by construction.
- **Independence test**: a unit is independent iff its file set is disjoint
  from its siblings' and it imports none of their NEW code. Otherwise it is a
  dependent unit (depth) or a join (merge).

## Procedure

Track the tree in the harness todo toolset (`todo_list`): one entry per child
unit in the fan-out, marked complete only when the leaf's gate has re-run in the
parent and the stream is retired, and marked skipped when a unit does not apply
— the todo list is the execution record; status prose only reports outcomes.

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
   - Dependent chain → one bookmark per link; open each PR per `sks-pr`
     (body via `--body-file`, never inline `--body`), link the base-chained
     PRs into a native stack, then land the TOP link with
     `gh stack merge <top-pr> --yes --squash` — GitHub waterfalls every
     parent below in one action (see `sks-land`). Base chaining alone is
     not a stack.
   - PR↔issue linkage and duplicate/stack checks belong to `sks-pr`;
     Development-link mechanics to `sks-triage/references/pr-scope.md`.

5. **Verify bottom-up** — each leaf's checks run IN its workspace; dispatcher
   re-runs them (subagent self-reports aren't evidence). Retire with
   `jj workspace forget <name>`; refresh idle with `jj workspace update-stale`.

## Fan-out via delegation

Each child: workspace path, unit gates, commit shape (plain English + the org
co-author trailer). Parent re-verifies every gate via `terminal` in each
workspace before reporting done. Dispatch the harness delegation primitive
(mapping: `references/harness-delegation.md`): **one task per leaf**, the
goal carries the contract; never bundle two leaves (defeats isolation).
Course-correct a RUNNING child with the delegation steer (the text lands
on its next tool result) — use it for contract-bound corrections such as
an upstream defect found mid-pass; never re-dispatch a finished leaf to
add scope. With a board, each child works its claimed card (the worker receives
`HERMES_KANBAN_TASK`) and the parent completes the card only after re-running
the leaf gate. Dispatch skeleton:

```python
delegate_task(
    tasks=[
        {
            "goal": "Implement <repo>.<unit>: <contract>. Workspace: "
            "../<repo>.<unit>. Gates: <N>. Commit plain-English + "
            "'<org co-author trailer>'.",
            "context": "repo <org>/<repo>; rooted at trunk; "
            "one workspace per unit per sks-async.",
            "toolsets": ["terminal", "file"],
        },
    ]
)
```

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

## Pitfalls

- **Pseudo-independent units** (overlapping file sets) → merge conflicts at
  join; fix the decomposition, not the conflict.
- **Workspaces share the repo** — bookmarks and the commit graph are GLOBAL:
  one bookmark per unit, never two streams on one bookmark.
- **Fan-out before contracts** — spawning children without fixed gates
  reproduces the prose-enforcement failure the gates exist to prevent.
- Forgetting `jj workspace update-stale` on a workspace left idle while the
  trunk advanced — it does not auto-advance.
- **A child's "committed" status is not evidence.** Read each workspace
  before landing: `git status --porcelain` must be empty and `git log -1`
  must show the intended subject and co-author trailer — a child that dies
  mid-pass (provider error, timeout) leaves its edits uncommitted, and one
  that snapshots mid-flight counts a raw undescribed commit as done.
- **Run the formatter on the unit's file set, never the tree.** A repo with
  pre-existing format drift reformats unrelated files on a full run and
  committing them ships churn: after any formatter pass, `git checkout --`
  every touched file outside the unit's scope before the commit.
- **A repo hook can refuse a child's commit** (Signed-off-by demands, lint
  hooks): bypass with `git -c core.hooksPath=/dev/null commit` only when
  the gate is enforced elsewhere (signing at push) — never skip the
  substantive gate.
- **An upstream defect found during one stream's pass is steered into that
  stream's edit set** when it lives inside the stream's scope — one PR
  carries the fix; opening a parallel fix PR forks the same hunk into two
  landings.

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
