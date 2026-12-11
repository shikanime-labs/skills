# Harness reference

Read this file when running under the Hermes harness. Other harnesses ship
their own task-ledger toolset; catalog skill bodies stay harness-neutral and
name their toolsets only through this file.

## Execution ledger

Track the unit in the harness todo toolset (`todo_list`): one entry per
isolation unit, marked complete only when the unit's gates have passed and been
re-read, and marked skipped when a phase does not apply — the todo list is the
execution record; status prose only reports outcomes.

## Durable escalation card contract

- Create the card with the full delegation contract in the body:
  `kanban_create(title, assignee, body, parents=[ids], priority, skills=[...])`.
- Express inter-unit dependencies as edges: `kanban_link(parent, child)`.
  `kanban_heartbeat(task)` keeps a long unit marked live; `kanban_comment`
  carries notes durable across worker runs.
- The worker receives `HERMES_KANBAN_TASK` pointing at its claimed card. It
  closes with `kanban_complete(summary, metadata)` — changed_files/findings go
  in metadata — or stalls with
  `kanban_block(kind=dependency|needs_input|capability|transient, reason)`.
- Verification read: `kanban_show` the card and check its completion
  metadata against the real artifacts before closing it.
