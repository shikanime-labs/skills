# sks-autopilot: Mistral Vibe reference

The Mistral Vibe mechanisms behind the three policies. The scheduler
mechanics live in `sks-schedule` `references/vibe.md`; the
Desktop-vs-CLI split and the trust rules are in `sks-harness`
`references/vibe.md`.

## Policy state

No native toggles: the `cron` tool roster is the record — the stable
job id is the idempotency key.

## Triggers

- The `cron` tool (`schedule` / `list` / `cancel`) manages the
  recurring prompts, persisted across resumes.
- Desktop keeps a Background processes panel; the CLI runs headless
  with `vibe -p`. A headless run never prompts for trust, so an
  unattended run in a project passes `--trust`.

## auto-pr

Scheduled prompts per `sks-schedule`; the prompt names the repo and
routes to `sks-pr`.

## auto-fix

Scheduled prompts per `sks-schedule`; the prompt names the repo and
routes to `sks-review`.

## auto-archive

Sessions archive from inside a Desktop session, and session logs live
under `~/.vibe/logs/session/`. The policy archives the session of a
merged or closed PR and reclaims the workspace through `sks-gc` —
dry-run first, never forced.
