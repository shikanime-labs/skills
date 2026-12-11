# Harness reference

Read this file when running under the Hermes harness. Other harnesses ship
their own task-ledger toolset; catalog skill bodies stay harness-neutral and
name their toolsets only through this file.

## Execution ledger

Track the sweep in the harness todo toolset (`todo_list`): one entry per reclaim
class (workspaces, dangling bookmarks, remote branches, scratch), marked
complete only when verification shows the class reclaimed, and marked skipped
when the host makes a class a no-op — the todo list is the execution record;
status prose only reports outcomes.
