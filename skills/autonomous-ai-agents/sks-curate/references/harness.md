# Harness reference

Read this file when running under the Hermes harness. Other harnesses ship
their own task-ledger toolset; catalog skill bodies stay harness-neutral and
name their toolsets only through this file.

## Execution ledger

Track the pass in the harness todo toolset (`todo_list`): one entry per step of
the curation procedure, marked complete only when the step's done condition
holds and its output is verified, and marked skipped when the step does not
apply — the todo list is the execution record; status prose only reports
outcomes.

This is the catalog-standard tracker wording the audit looks for: the body
carries the harness-neutral execution-ledger line, and this file names the
Hermes toolset behind it.
