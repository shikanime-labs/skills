# Harness reference

Read this file when running under the Hermes harness. Other harnesses ship
their own task-ledger toolset; catalog skill bodies stay harness-neutral and
name their toolsets only through this file.

## Execution ledger

Track the wave in the harness todo toolset (`todo_list`): one entry per unit in
the swarm, marked complete only when the unit's gate has re-run in the parent
and its board card is reconciled, and marked skipped when a unit does not apply
— the todo list is the execution record; status prose only reports outcomes.

## Swarm board primitives

- One card per unit under a parent swarm card
  (`kanban_create(title, assignee, body, parents=[ids], priority,
  skills=[...])`); assignee = the profile/host that will run the unit.
- Long units send `kanban_heartbeat(task)` so the dispatcher sees liveness
  instead of reclaiming a still-working card.
- Reconcile each unit with `kanban_complete(summary, metadata)` — metadata
  carries `changed_files`/`findings` — or `kanban_block` with a `kind` and a
  reason.
- Time- or event-gated units go to `kanban_schedule` instead of sleeping; the
  card resumes on its own when the time or event arrives.
- `kanban_list` / `kanban_show` read board state; `kanban_comment` leaves
  durable notes that survive across worker runs.
