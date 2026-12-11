# Harness reference

Read this file when running under the Hermes harness. Other harnesses ship
their own task-ledger toolset; catalog skill bodies stay harness-neutral and
name their toolsets only through this file.

## Execution ledger

Track the work in the harness todo toolset (`todo_list`): one entry per
work item (gate, review round, investigation phase, issue, or hypothesis
check; one plain entry for a single short action), marked complete only
when the item's gate has passed and the read-back confirms it, and marked
skipped with a reason when the item does not apply — the todo list is the
execution record; status prose only reports outcomes.

## Board projection (step 8 detail)

One card per unit:
`kanban_create(title, assignee, body, parents, priority, skills)` with
the issue link and an acceptance-criteria pointer in the body — the
card references the issue, never restates it — assignee set to the
profile that will run the unit, priority mirroring the plan ordering.
Dependency order rides the graph: `parents=[...]` at create or
`kanban_link(parent, child)` after, so a card sits `todo` and
auto-promotes to `ready` only when every parent is done; the dispatcher
then claims it and spawns the assigned profile in an isolated
workspace. Time-gated units are parked with `kanban_schedule` against
their Start date instead of being claimed early. Event-gated units
(start gate = another repo's PR merge plus a Flux roll — no parent
card exists to hang the gate on) are created AND parked in the same
pass: `kanban_create` then `kanban_block(kind=needs_input,
reason=<the gate>)` — a created card sits `ready` and the dispatcher
can claim it in the seconds before a later park lands. The gate lives
in the block reason and lifts with `kanban_comment` (gate satisfied,
evidence) followed by `kanban_unblock`. Worker lifecycle on
the unit: `kanban_heartbeat(task)` on long runs, `kanban_comment` for
durable notes across runs, `kanban_complete(summary, metadata)` only as
a verified handoff — a child self-report is never proof — and
`kanban_block(kind, reason)` (`dependency` / `needs_input` /
`capability` / `transient`) on a structured stall. Read board state
with `kanban_list` / `kanban_show`; the spawned worker receives
`HERMES_KANBAN_TASK`. No kanban in the harness → degrade gracefully:
the GitHub board and issue ledger stay the state, record the no-op.

## Shell CLIs

Read enabled skill state with:

```bash
hermes skills list --enabled-only
```

From a shell, read card state with
`hermes kanban --board <slug> list --tenant <tenant> --json` —
`--board` precedes the subcommand, and cards are not rows in the
profile's session store.
