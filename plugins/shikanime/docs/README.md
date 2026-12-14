# shikanime plugin docs

| Page | Covers |
| --- | --- |
| [Gate rules](#gate-rules) | What each rule blocks and how a call gets through |

The plugin ships two hooks, `pre_tool_call` and
`kanban_task_completed`, implemented in `__init__.py`. The gate blocks
a tool call until the session has loaded, through `skill_view`, the
skill that owns that call. Gate state is a GitHub ticket ledger: each
gated session gets one issue titled `skill gate: <session>` whose body
carries a `- [ ]` verification block over the rules; loading a skill
ticks its line. No local database. Issues live in `SKILLGATE_REPO`
(default `shikanime-labs/skills`) through `gh api`.

## Gate rules

| Skill | Blocks |
| --- | --- |
| `sks-context` | the first tool call of a session |
| `sks-design` | `write_file` and `patch` on `.css`, `.scss`, `.tsx`, `.jsx`, `.vue`, `.svelte` and `.html` files |
| `sks-pr` | `gh pr create` and `gh pr edit` |
| `sks-issue` | `gh issue create` |
| `sks-review` | `gh pr review` and `pulls/<n>/reviews` |
| `sks-commit` | `jj describe`, `jj commit` and `git commit` |
| `sks-milestone` | `kanban_create` |

A blocked call returns a message naming the skill to load; loading it
via `skill_view` (any spelling of the name counts) lets the call
through. Each rule blocks at most `MAX_BLOCKS` times per session and
path; the next attempt passes, so a session cannot loop. The rules
table lives in `RULES` in `__init__.py`; every skill it names must
exist in the catalog, and the repo test suite fails otherwise.

## Kanban integration

- A tool call carrying a `task_id` (a dispatched kanban worker) counts
  `sks-context` as loaded for that session.
- `kanban_task_completed` comments on the task, through
  `kanban_comment`, with the skills each worker session loaded and the
  rules that gated it before load. A failed dispatch is swallowed.
