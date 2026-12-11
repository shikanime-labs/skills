# Harness reference

Read this file when running under the Hermes harness. Other harnesses ship
their own task-ledger toolset; catalog skill bodies stay harness-neutral and
name their toolsets only through this file.

## Execution ledger

Track the work in the harness todo toolset (`todo_list`): one entry per work
item (gate, review round, investigation phase, issue, or hypothesis check; one
plain entry for a single short action), marked complete only when the item's
gate has passed and the read-back confirms it, and marked skipped with a reason
when the item does not apply — the todo list is the execution record; status
prose only reports outcomes.

## Durable pull primitives

- **Pull.** `kanban_list` and take the highest-priority `ready` card once
  the admission gate passes on the kanban count; `kanban_show` plus its
  `kanban_comment` history is the ledger read before the ladder.
  Inter-unit dependencies are edges: `kanban_link(parent, child)`.
- **Run.** The worker receives `HERMES_KANBAN_TASK` pointing at its claimed
  card; `kanban_heartbeat` on long units, `kanban_comment` for notes that
  must survive across worker runs.
- **Close.** `kanban_complete(summary, metadata)` with the evidence, or
  `kanban_block(kind, reason)` for a structured stall — a child
  self-report is not proof.
- **Time gates.** An item waiting on a time or an external event goes to
  `kanban_schedule` — it parks in `scheduled` and resumes on its own —
  instead of being re-polled on every tick of the loop.
