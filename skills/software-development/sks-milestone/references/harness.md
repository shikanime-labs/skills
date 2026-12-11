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

## Board read primitives

Run the milestone drift audit with `kanban_list` (drill in with
`kanban_show`) alongside the GitHub state: a card stuck `running` or
`blocked` whose issue has moved — closed, retitled, or off the milestone —
is drift between the board and GitHub; surface it in the audit report, do
not silently re-file the card.
