# shikanime plugin docs

| Page | Covers |
| --- | --- |
| [Gate rules](#gate-rules) | What each rule blocks and how a call gets through |

The plugin ships one hook, `pre_tool_call`, implemented in
`../gating.py`. It blocks a tool call until the session has loaded,
through `skill_view`, the skill that owns that call.

## Gate rules

| Skill | Blocks |
| --- | --- |
| `sks-context` | the first tool call of a session |
| `sks-design` | `write_file` and `patch` on `.css`, `.scss`, `.tsx`, `.jsx`, `.vue`, `.svelte` and `.html` files |
| `sks-pr` | `gh pr create` and `gh pr edit` |
| `sks-issue` | `gh issue create` |
| `sks-review` | `gh pr review` and `pulls/<n>/reviews` |
| `sks-commit` | `jj describe`, `jj commit` and `git commit` |

A blocked call returns a message naming the skill to load; loading it
via `skill_view` (any spelling of the name counts) lets the call
through. Each rule blocks at most `MAX_BLOCKS` times per session and
path; the next attempt passes, so a session cannot loop. The rules
table lives in `RULES` in `../gating.py`; every skill it names must
exist in the catalog, and the repo test suite fails otherwise.
