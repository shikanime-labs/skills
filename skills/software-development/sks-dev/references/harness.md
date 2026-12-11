# Harness reference

Read this file when running under the Hermes harness. Other harnesses ship
their own task-ledger toolset; catalog skill bodies stay harness-neutral and
name their toolsets only through this file.

## Execution ledger

Track the unit in the harness todo toolset (`todo_list`): one entry per
lifecycle phase, marked complete only when the phase's gate has passed and the
phase's work is done, and marked skipped when the phase does not apply (e.g.
phase 0 on an already-converged discussion) — the todo list is the execution
record; status prose only reports outcomes.

## Board card lifecycle

The kanban card is the state layer around the lifecycle phases: the issue
stays the contract, the PR the artifact, card metadata the evidence.

At loop start, claim the unit's card if it came from the board, or create
one (`kanban_create` with the issue reference and `parents` for
dependencies) if the unit became executable without one. Heartbeat long
builds (`kanban_heartbeat`), park with
`kanban_block(kind=dependency|needs_input|capability|transient, reason)`,
and close with `kanban_complete(summary, metadata)` — `changed_files` and
the PR link in metadata — only after the landing is verified; a
self-report is never proof. Durable notes across worker runs go in
`kanban_comment`.

Verification: `kanban_show` reports the card `done` with the summary and
metadata (`changed_files`, PR link) the unit actually produced — never
completed on the worker's own say-so.

When the harness has no kanban, degrade gracefully to the todo ledger.
