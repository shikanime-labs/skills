# Harness reference

Read this file when running under the Hermes harness. Other harnesses ship
their own task-ledger toolset; catalog skill bodies stay harness-neutral and
name their toolsets only through this file.

## Execution ledger

Track the job in the harness todo toolset (`todo_list`): one entry per procedure
step, marked complete only when the step's "Completes when" readback has passed,
and marked skipped with a reason when a step does not apply (e.g. the watchdog
wrapper on a producer that is not a watchdog) — the todo list is the execution
record; status prose only reports outcomes.

## Producer kanban-first block

```text
hermes kanban create '<title>' \
  --body '<id, drift found, one-line fix>' \
  --assignee default --skill sks-curate --priority 55 \
  --created-by cron \
  --idempotency-key 'cron:<job-name>:<unit identity>' --json
```

The idempotency key derives from the unit's stable identity so re-sweeps
dedupe instead of spawning twins.

## Cron CLI surface

Under the Hermes harness, `hermes cron list` shows the job summary used
as the read-back gate, and `hermes cron edit` has no `--toolsets` flag —
`enabled_toolsets` and `continuity` are store-supported but only
reachable through `cronjob_manage` `update`. Skill bodies name the CLI
only through this file.
