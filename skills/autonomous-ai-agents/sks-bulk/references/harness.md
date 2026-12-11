# Harness reference

Read this file when running under the Hermes harness. Other harnesses ship
their own task-ledger toolset; catalog skill bodies stay harness-neutral and
name their toolsets only through this file.

## Execution ledger

Track the batch in the harness todo toolset (`todo_list`): one entry per target
(mirroring its plan-file row), marked complete only when the target's live state
is verified after the batch, and marked skipped when a target drops out of the
set — the todo list is the execution record; status prose only reports outcomes.

## Board as batch resumability

On a harness with kanban primitives, the board is the resumability layer
for big batches: one card per target (or per target batch) via
`kanban_create(title, assignee, body, parents=[ids], priority,
skills=[...])`, so an interrupted sweep resumes from the board instead of
re-driving the whole plan file. Long batches send `kanban_heartbeat(task)`;
each target's result lands in card metadata via
`kanban_complete(summary, metadata)`, and a stalled target calls
`kanban_block(kind=dependency|needs_input|capability|transient, reason)`
instead of dying silently.
