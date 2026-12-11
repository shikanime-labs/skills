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

## Board card lifecycle and drift

A card created with `kanban_create(title, assignee, body, parents=[ids],
priority, skills=[...])` sits in `todo` until every parent is done, then
auto-promotes to `ready`; `kanban_link(parent, child)` encodes the
dependency edge. When a card completes via
`kanban_complete(summary, metadata)`, the Projects Status follows in the
same unit; when a human moves a Projects item, the card follows via
`kanban_comment` / `kanban_show` reconciliation. A child self-report is
never proof — verify the live issue/PR state before completing the card or
flipping the Status. No kanban in the harness: degrade gracefully — the
Projects board and the existing ledger carry the work state alone.

## Admission gate CLI read

```bash
hermes kanban list --assignee <profile> --json \
  | jq -e --argjson limit "$LIMIT" '[.[]
      | select(.status == "running" or .status == "review")]
    | "kanban active=\(length) limit=\($limit) "
      + (if length >= $limit then "REFUSE" else "ADMIT" end)'
```

A harness without `hermes` has no kanban read: the Projects verdict alone
decides.
