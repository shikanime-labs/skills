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

## Board primitives

A card is created when a unit becomes executable — by `sks-plan` when a
unit is scheduled, by `sks-iterate` when work is picked up — wired to its
dependencies with the harness kanban primitives (`kanban_create` with
`parents`, `kanban_link`; `kanban_schedule` parks a card waiting on a
time or external event), and closed only on verified evidence
(`kanban_complete` with the artifacts in metadata; `kanban_block` with a
`kind` when a unit stalls).
