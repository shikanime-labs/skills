# Scheduler Surface Locators

The scheduler doctrine in `SKILL.md` is harness-neutral; the per-harness
implementations live in `sks-context`'s mapping files — one owner per
surface. This locator names the owner file, section, and primitives for
each harness so the route is one hop. Procedures are never restated
here.

- Hermes — `sks-context` `references/hermes.md`, section (e) Scheduler:
  the `cronjob_manage` tool, the `jobs.json` store, producer config,
  the watchdog contract, and the drift pitfalls.
- dsh — `sks-context` `references/dsh.md`, section (e) Scheduling:
  `schedule_create`, `schedule_list`, `schedule_view`, `schedule_edit`
  with RFC 5545 recurrence.
- Mistral Vibe — `sks-context` `references/vibe.md`, section (e)
  Scheduling: the `cron` tool with interval or cron-expression
  recurrence.
- AutoClaw — `sks-context` `references/autoclaw.md`, section (e)
  Scheduling: the `cron/jobs.json` store with at-timestamp and
  cron-expression schedules.
- Harnesses without a scheduler surface degrade to the issue plus the
  ledger, or to system cron — per `sks-context`
  `references/harness.md`.
