# Harness reference

Read this file when running under the Hermes harness. Other harnesses ship
their own task-ledger toolset; catalog skill bodies stay harness-neutral and
name their toolsets only through this file.

## Execution ledger

Track the landing in the harness todo toolset (`todo_list`): one entry per
landing gate, marked complete only when the gate's check has passed on the
current head and been read back, and marked skipped with a reason when the gate
does not apply — the todo list is the execution record; status prose only
reports outcomes.

## Board card on landing

When the harness carries a kanban board, the unit's card lands with the
PR. After the merge and the deliberate issue close, close the card with
`kanban_complete(summary, metadata)` — metadata carries the PR url, the
squash commit, and the verification evidence; a worker self-report is
never proof, so complete only from verified state. While landing is
blocked — unresolved review threads, red CI, a ruleset wall — the card
goes `kanban_block(kind, reason)`: `kind=dependency` for review or parent
work, `kind=transient` for CI flake or infra, so the board reflects
reality instead of a card stuck `running` over a merged PR. No kanban in
the harness → recorded no-op; the issue ledger stays the state.
