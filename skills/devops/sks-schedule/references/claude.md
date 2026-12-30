# sks-schedule: Claude Code reference

The Claude Code scheduler mechanics, behind the scheduler surface of
`sks-harness` `references/claude.md`. Source: the docs at code.claude.com
(`routines`, `scheduled-tasks`), read 2026-12-30.

## (e) Scheduling

Prefer an event over a schedule: a GitHub trigger or a PR subscription wakes
the agent once, while a poll pays for every empty run. When only time can wake
the work, take the first row that fits:

| Need | Use | Minimum interval |
| --- | --- | --- |
| runs with the machine off | cloud scheduled task, `/schedule` | 1 hour |
| needs local files or tools | Desktop scheduled task | 1 minute |
| a wait that ends before the session does | `/loop`, or a one-time reminder | 1 minute |
| no claude.ai login | system cron and `claude -p` | the cron's own |

- A cloud task starts on a schedule, an API call or a GitHub event. It works in
  a fresh clone and pushes to `claude/` branches unless its prompt names
  another. It runs in auto mode by default.
- `/schedule list`, `/schedule update` and `/schedule run` read the roster,
  change a task and start one. `/schedule` does not work inside a cloud
  session: use the web page there.
- Deferred work that must survive the session never goes to `/loop`: use a
  cloud or Desktop task.
- `/loop` tasks fire only while the session runs and is idle. A recurring one
  expires after 30 days, and missed runs are not caught up.
- The stable job identity is the idempotency key: the entry names the
  repo and the policy it serves, and re-creating the same entry
  updates instead of spawning a twin.
- A headless run cannot prompt interactively: scope it with the
  permission-mode and allowed-tools flags so it cannot escalate or
  stall waiting for an answer.
