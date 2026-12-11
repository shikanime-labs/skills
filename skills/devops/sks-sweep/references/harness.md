# Harness reference

Read this file when running under the Hermes harness. Other harnesses ship
their own task-ledger toolset; catalog skill bodies stay harness-neutral and
name their toolsets only through this file.

## Execution ledger

Track the sweep in the harness todo toolset (`todo_list`): one entry per
host/service swept, marked complete only when that unit's pass has run and its
counts (found, enqueued, deduped) have been delivered, and marked skipped with a
reason when a unit is out of scope for this run — the todo list is the execution
record; status prose only reports outcomes.
