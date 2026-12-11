# Harness reference

Read this file when running under the Hermes harness. Other harnesses ship
their own task-ledger toolset; catalog skill bodies stay harness-neutral and
name their toolsets only through this file.

## Execution ledger

Track the cycle in the harness todo toolset (`todo_list`): one entry per target
skill in the pass, marked complete only when the cycle's fitness numbers are
recorded for it, and marked skipped with a reason when a target is dropped — the
todo list is the execution record; status prose only reports outcomes.
