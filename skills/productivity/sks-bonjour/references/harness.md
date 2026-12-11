# Harness reference

Read this file when running under the Hermes harness. Other harnesses ship
their own task-ledger toolset; catalog skill bodies stay harness-neutral and
name their toolsets only through this file.

## Execution ledger

Track the pass in the harness todo toolset (`todo_list`): one entry per
source, marked complete only when the source's count is read back, skipped
when it does not apply — the todo list is the execution record.
