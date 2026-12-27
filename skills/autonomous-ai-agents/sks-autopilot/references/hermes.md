# sks-autopilot: Hermes reference

The Hermes mechanisms behind the three policies. The scheduler store
and mutation rules live in `sks-schedule` `references/hermes.md`;
this file maps the policies onto them.

## Policy state

Hermes ships no native automation toggles: the cron roster is the
record. A policy is on for a scope exactly when a `cronjob_manage`
job scoped to it exists in the `jobs.json` roster.

## Triggers

- The `cronjob_manage` tool creates, updates, and removes the jobs
  (`sks-schedule` `references/hermes.md` owns the shape). Job names
  follow `sks-schedule`: `<frequency>-<verb>-<subject>`.
- A one-shot run can also go through `terminal(background=true)`
  inside a session; the background wrapper quirks are in
  `sks-harness` `references/hermes.md`.

## auto-pr

Scheduled producer jobs per `sks-schedule`: the job prompt names the
repo and routes to `sks-pr`; it never carries the PR procedure.

## auto-fix

Scheduled producer jobs per `sks-schedule`: the job prompt names the
repo and routes to `sks-review`. The standard producer config applies
to both: continuity on, the core toolsets, no media generators.

## auto-archive

A scheduled job reads merged and closed PRs for the repo's branches
and reclaims the matching workspaces through `sks-gc` — dry-run
first, dirty and untracked reported, never forced. Hermes session
state lives in `~/.hermes/sessions.db` (the home layout is in
`sks-harness` `references/hermes.md`); retention is a harness
concern this policy never deletes around.
