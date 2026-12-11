# Harness reference

Read this file when running under the Hermes harness. Other harnesses ship
their own task-ledger toolset; catalog skill bodies stay harness-neutral and
name their toolsets only through this file.

## Execution ledger

Track the tree in the harness todo toolset (`todo_list`): one entry per child
unit in the fan-out, marked complete only when the leaf's gate has re-run in the
parent and the stream is retired, and marked skipped when a unit does not apply
— the todo list is the execution record; status prose only reports outcomes.

## Board mirror of the fan-out tree

Mirror the fan-out tree onto the harness kanban board — the durable live
state — with one card per leaf
(`kanban_create(title, assignee, body, parents=[ids], priority,
skills=[...])`) and `kanban_link(parent, child)` edges reproducing the tree
exactly — depth (B needs A) and joins (C needs A AND B).

- Each delegation child works its claimed card (the worker receives
  `HERMES_KANBAN_TASK`), sends `kanban_heartbeat(task)` on long units, and
  leaves durable notes with `kanban_comment`.
- The parent re-verifies each leaf gate before closing its card:
  `kanban_complete(summary, metadata)` with `changed_files`/`findings`; a
  stall is `kanban_block(kind=dependency|needs_input|capability|transient,
  reason)`. A child self-report is not proof.
- A leaf waiting on a time or an external event goes to `kanban_schedule`;
  it resumes on its own instead of being polled.
- `kanban_list` / `kanban_show` show the tree's live shape.
