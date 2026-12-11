# Harness reference

Read this file when running under the Hermes harness. Other harnesses ship
their own task-ledger toolset; catalog skill bodies stay harness-neutral and
name their toolsets only through this file.

## Execution ledger

Track the switched section in the harness todo toolset (`todo_list`): one entry
per procedure step, marked complete only when the step's proof has run (`gh api
user` for the flip, `gh auth status` for the restore), and marked skipped when a
step does not apply — the todo list is the execution record; status prose only
reports outcomes.
