# sks-autopilot: AutoClaw reference

The AutoClaw mechanisms behind the three policies. The scheduler
store shape lives in `sks-schedule` `references/autoclaw.md`; the
config and state surfaces are in `sks-harness` `references/autoclaw.md`.

## Policy state

No native toggles: the `cron/jobs.json` roster is the record; the
stable job `id` is the idempotency key.

## Triggers

- A `cron/jobs.json` job with `sessionTarget = "isolated"` runs the
  policy unattended.
- The `autoclaw` CLI runs one-shot tasks — `autoclaw "<task>" -y -n`
  (upstream docs) — for a manual or externally scheduled pass.
- The per-agent skill allowlist in `openclaw.json` gates which agent
  may run a policy job.

## auto-pr

Scheduled jobs per `sks-schedule`; the payload names the repo and
routes to `sks-pr`.

## auto-fix

Scheduled jobs per `sks-schedule`; the payload names the repo and
routes to `sks-review`.

## auto-archive

A scheduled job reclaims the workspaces of merged or closed PRs
through `sks-gc` — dry-run first, never forced. AutoClaw session
state lives in `state/openclaw.sqlite` and the team-runs registry in
`agent-team-sessions.json`; this policy never deletes around them.
