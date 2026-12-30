---
name: sks-task
description: >-
  Use when a task, todo, timeline, kanban card, or GitHub tasklist needs a home
  or a runner: classify it by lifetime and audience, then route it to the
  surface and skill that owns it.
user-invocable: false
version: 0.5.1
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on: []
  hermes:
    tags:
      - tasks
      - routing
    related_skills:
      - sks-plan
      - sks-project
      - sks-iterate
      - sks-triage
      - sks-harness
platforms:
  - linux
  - macos
  - windows
---

# Task Routing

## When to Use

- A task, todo, timeline, kanban card, or GitHub tasklist needs a home
  or a runner.
- An agent must classify where work lives before creating it.
- A change must fan out into parallel, isolated streams — one worktree
  per unit, each landed as its own PR.

Not for executing the routed unit — the runner owns that.

## Routing index

This catalog's router for the task axis, in the `sks-edit` mold: the
body carries the index, the doctrine lives at the owners. The selection
rule — a task notion routes to a surface by its lifetime and audience,
never by the harness's word for it — is `sks-harness`
`references/harness.md`. This skill names the runner; `references/surfaces.md`
is the entry index over the per-harness implementation files beside it.

Fan-out execution is `references/fan-out.md` — read it when a unit splits
into parallel isolated children (worktree mechanics, leaf contract, board
mirror, per-harness dispatch mapping). Org specifics:
`sks-harness` `references/shikanime.md` in a shikanime org (worktree naming, remote
split); `sks-harness` `references/cloud-pi-native.md` in the cloud-pi-native/console
repository (French artifacts, co-author trailer, draft PRs with `Refs #N`).

| Task notion | Surface | Runner |
| --- | --- | --- |
| Small unit | inline session/thread | current skill or `delegate_task` |
| Internal split | harness delegation/todo | `delegate_task` or `sks-task` |
| Session-scoped personal items | ledger | the current skill; toolset per `sks-task` `references/` |
| Work that outlives the session, or feeds a dispatcher | board | `sks-plan` plans, `sks-project` boards, `sks-iterate` runs |
| An objective decomposed into dependency-ordered units | GitHub issue tree | `sks-plan` cuts it, `sks-triage` wires it |
| A tasklist or sub-issue write | GitHub relationships | `sks-triage` |
| Recurring or time-gated work | scheduler | `sks-schedule` for the producer contract |

Forge boundary: the GitHub rows apply only to an external contract or an
explicit user request. Internal splitting stays in the harness, and a PR may
open without a linked issue. An issue-originated webhook traverses the
existing issue/card instead of creating another unit.

## Procedure

1. Classify the notion by lifetime and audience per
   `sks-harness` `references/harness.md`; the implementation file and section
   for the surface are in `references/surfaces.md`.
2. Route to the runner above; the runner owns the shape and its
   procedure.
3. One notion, one surface: never mirror a task into a second surface.

## Pitfalls

- **A wrapper for the selection rule.** The selection rule has one owner,
  `sks-harness`; the body routes and never restates it, and the per-harness
  implementations live in `references/`.
- **Mirrored tasks.** The same work in a board card and a goal leaf is
  two ledgers. Pick the surface the lifetime demands and move the
  task, not copy it.

## Verification

- Both manifests parse and list sks-task exactly once; the README
  table carries the row.
- The routed runner loads: its frontmatter name matches its directory.

## See also

- `sks-harness` — the harness surface selection rule this router
  applies.
- `sks-plan`, `sks-project`, `sks-iterate`, `sks-triage`,
  `sks-schedule` — the runners.
- `references/plan-lookup.md` — entry rule for every skill that works a
  planned item.
- `references/acceptance-ledger.md` — when an acceptance box may be ticked,
  struck, or reported.

## Execution ledger

Track the routing in the execution ledger: one entry per routed
notion, marked complete only when the runner accepted it and the
read-back confirms it, and marked skipped with a reason when the item
does not apply. Read this skill's `references/` for the ledger toolset of the
harness in use.

When the routed work is a repeated trial — rollouts, probes, candidate
comparison — the ledger is decision-grade and append-only: one line per
trial with its mark (accept, watch, reject), a coherence check against
the prior accepted winner, and the promotion-gate result. Confidence
earned by repetition is never approval; a destructive or live step
promotes only on an explicit gate — the candidate beats the prior winner
on the chosen metric, checks and replay pass, risk limits are explicit,
the evidence is durable, and the operator approves the live step. Default
to dry-run, preview, or staged mode until then.
