# Harness reference

Read this file when running under the Hermes harness. Other harnesses ship
their own task-ledger toolset; catalog skill bodies stay harness-neutral and
name their toolsets only through this file.

## Execution ledger

Track the run in the harness todo toolset (`todo_list`): one entry per probe
(one per trial when `sks-async` fans the run out), marked complete only when the
promote-or-discard verdict is recorded with its evidence, and marked skipped
when a probe shape does not apply — the todo list is the execution record;
status prose only reports outcomes.
