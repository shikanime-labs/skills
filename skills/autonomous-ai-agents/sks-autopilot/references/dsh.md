# sks-autopilot: dsh reference

The dsh mechanisms behind the three policies. The scheduler mechanics
live in `sks-schedule` `references/dsh.md`; the session layout is in
`sks-task` `references/dsh.md`.

## Policy state

No native toggles: the scheduled-task roster is the record —
`schedule_list` reads it back.

## Triggers

- `schedule_create` declares the recurring policy job; the target
  delivers into this session or a new one.
- A durable automation can also ride a plugin installed through
  `plugin_manager`; the roster still records which policies are on.
- A long unattended objective rides a goal — `create_goal` — with
  the task tree as the checkable ledger.

## auto-pr

Scheduled jobs per `sks-schedule`; the prompt names the repo and
routes to `sks-pr`.

## auto-fix

Scheduled jobs per `sks-schedule`; the prompt names the repo and
routes to `sks-review`.

## auto-archive

Session records live under `~/.dsh/sessions/<encoded-cwd>/`. The
policy reclaims the workspace through `sks-gc` — dry-run first,
dirty and untracked reported, never forced — and leaves session
retention to the harness.
