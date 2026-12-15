# shikanime plugin docs

The plugin ships two hooks, `pre_tool_call` and `kanban_task_completed`,
implemented in `__init__.py`. It never blocks a tool call and posts no
comments. Progress is the tick list on a GitHub ticket: one issue per
session titled `skill ledger: <session>`, whose body carries a
`- [ ]` line per tracked skill. No local database. Issues live in
`SKILL_LEDGER_REPO` (default `shikanime-labs/skills`) through `gh api`,
with an optional `SKILL_LEDGER_TOKEN`.

## Ledger

- The tick list covers the skills in `SKILLS` in `__init__.py`; every
  skill it names must exist in the catalog, and the repo test suite
  fails otherwise.
- A session opens its ticket on its first `skill_view`, or on its first
  call when it carries a `task_id`. Loading a skill under any spelling
  of its name ticks its line.
- On `kanban_task_completed` the task's tickets close, so a finished
  task reads as a closed ticket with its ticks intact.
- A GitHub outage is swallowed.
