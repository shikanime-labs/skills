# Cron Fleet Sweep

The daily audit of the Hermes cron fleet: every job in the agent's own
scheduler (`~/.hermes/cron/jobs.json`, fired by the Hermes ticker —
not kube CronJobs). Read-only: enumerate drift, enqueue cards, deliver
counts; never edit, pause, or remove a job inline. Mutation
conventions (naming, toolsets, renames, idempotency keys) are owned by
`sks-schedule` — this sweep only sees them.

## Units

Enumerate per job and flag each drift kind as its own unit
(`<job id>` plus drift kind):

- **Name shape** — recurring jobs are
  `<frequency>-<verb>-<subject>` (`daily-sweep-github`,
  `weekly-audit-fleet-efficiency`).
- **Agent config** — agent jobs carry `continuity: true` and the core
  seven toolsets `terminal, file, web, browser, code_execution,
  skills, kanban`. Watchdog jobs carry `no_agent: true` with a script.
- **Paused drift** — `enabled: false` with a null `paused_reason` is
  unexplained downtime worth a card.
- **Dead one-shots** — `repeat` completed and schedule passed: dead
  weight plus any draft directories they left behind.
- **Silent rot** — watchdog jobs whose runs stopped producing output
  (a GC'd interpreter path reads as rc=127 failures in run history).

## Cross-check the other cron world

Kube CronJobs in the cluster are a separate surface (wedged schedules,
backoff-limit exhaustion, stale `next_schedule`); audit them as their
own units via the cluster read, and never conflate the two stores —
a sweep may cover both, but each keeps its own tooling and identity.

## Run shape

Silent when green; on drift, one kanban card per unit keyed
`cron:<unit identity>`, then deliver counts. Read the store back with
python (`json.load`, unwrap `jobs`) — `hermes cron list` shows the
summary but not `enabled_toolsets` or `continuity`.
