# Harness reference

Read this file when running under the Hermes harness. Other harnesses ship
their own task-ledger toolset; catalog skill bodies stay harness-neutral and
name their toolsets only through this file.

## Execution ledger

Track the train in the harness todo toolset (`todo_list`): one entry per
upgrade-train phase and per host/service validated, marked complete only when
the phase's gate has passed and the live state has been read back, and marked
skipped with a reason when a phase does not apply (e.g. lane A's running-state
validation on a trivial fix) — the todo list is the execution record; status
prose only reports outcomes.
