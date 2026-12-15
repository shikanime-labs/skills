# shikanime plugin docs

| Page | Covers |
| --- | --- |
| [Ledger](#ledger) | What gets recorded and where |
| [Kanban integration](#kanban-integration) | Worker tickets and completion receipts |

The plugin ships two hooks, `pre_tool_call` and
`kanban_task_completed`, implemented in `__init__.py`. It never blocks a
tool call. Each skill a session loads through `skill_view` is ticked on
a GitHub ticket ledger: one issue per session titled
`skill gate: <session>` whose body carries a `- [ ]` checklist over the
tracked skills. No local database. Issues live in `SKILLGATE_REPO`
(default `shikanime-labs/skills`) through `gh api`.

## Ledger

The checklist covers the skills in `SKILLS` in `__init__.py`; every
skill it names must exist in the catalog, and the repo test suite fails
otherwise. Loading a skill under any spelling of its name ticks its
line. A session opens its ticket on its first `skill_view`, or on its
first call when it carries a `task_id`. A GitHub outage is swallowed.

## Kanban integration

- A tool call carrying a `task_id` (a dispatched kanban worker) opens
  the session ticket bound to that task.
- `kanban_task_completed` comments on the task, through
  `kanban_comment`, with the skills each worker session loaded, then
  closes the tickets. A failed dispatch is swallowed.
