# Task Surface Locators

The selection rule lives in `sks-harness` `references/harness.md`;
every implementation file below lives in this skill's `references/`. This
locator names the implementation file, section, and primitives for each task
surface so routing is one hop. Procedures are never restated here.

## Harness surfaces

- Hermes — `references/hermes.md`: ledger (b)
  `todo_list`; board (c) `kanban_create`, `kanban_link`,
  `kanban_schedule`, `kanban_heartbeat`, `kanban_comment`,
  `kanban_complete`, `kanban_block`, `HERMES_KANBAN_TASK`; scheduler (e)
  `sks-schedule` `references/hermes.md`.
- dsh — `references/dsh.md`: ledger (b) `todo_write`;
  board (c) `create_goal`, `update_goal`, `get_goal`, `timeline_tree`,
  `timeline_tasks`, `timeline_pull`, `timeline_read`,
  `timeline_reply`, `list_agents`, `send_message`; scheduler (e) `sks-schedule`
  `references/dsh.md`: `schedule_create`, `schedule_list`, `schedule_view`,
  `schedule_edit`.
- Mistral Vibe — `references/vibe.md`: ledger (b) the
  `todo` tool; board none — degrade to the issue plus the ledger;
  scheduler (e) the `cron` tool in `sks-schedule` `references/vibe.md`.
- AutoClaw — `references/autoclaw.md`: ledger (b)
  `session-goals.json`; board (c) the team-runs registry in
  `agent-team-sessions.json`; scheduler (e) `cron/jobs.json` in `sks-schedule`
  `references/autoclaw.md`.
- Claude Code — `references/claude.md`: ledger (b) the in-session todo
  list; board none — degrade to the issue plus the ledger; scheduler (e)
  no native scheduler — system cron plus headless `claude -p`, in
  `sks-schedule` `references/claude.md`.

## GitHub surfaces

- Relationship writes: `sks-triage` — sub-issues, blocked-by edges,
  Development links; `sks-plan` cuts the units first.
- Acceptance-tasklist boxes: the issue body ledger, owned by
  `sks-issue`.
- The Projects board: `sks-project` owns the item and field writes.
