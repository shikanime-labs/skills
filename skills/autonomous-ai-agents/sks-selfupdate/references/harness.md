# Harness reference

Read this file when running under the Hermes harness. Other harnesses ship
their own task-ledger toolset; catalog skill bodies stay harness-neutral and
name their toolsets only through this file.

## Execution ledger

Track the pass in the harness todo toolset (`todo_list`): one entry per in-scope
skill or profile, marked complete only when its delta is reported and the
acceptance gate has passed, and marked skipped with a reason when a skill is out
of scope — the todo list is the execution record; status prose only reports
outcomes.
