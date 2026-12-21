# sks-schedule: AutoClaw reference

The AutoClaw scheduler mechanics, behind the scheduler surface of `sks-harness`
`references/autoclaw.md`.

## (e) Scheduling

- `cron/jobs.json` holds `jobs[]` with `id`, `name`, `enabled`,
  `deleteAfterRun`, `agentId`, `sessionKey`, `schedule`, `sessionTarget`,
  `wakeMode`, `payload`, `delivery`, `state`.
- Observed shape: `schedule.kind = "at"` with an ISO `at` timestamp
  (cron expressions per the openclaw-compat docs), `sessionTarget =
  "isolated"`, `payload = {kind: "agentTurn", message: "..."}`,
  `delivery = {mode: "announce", channel: "none", bestEffort: true}`,
  `state.lastRunStatus`.
- The stable job `id` is the idempotency key: re-creating a job with the
  same id dedupes instead of spawning twins.
