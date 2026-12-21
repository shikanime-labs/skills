# sks-task: dsh reference

The dsh implementation of the task surfaces — the execution ledger,
(b), and the work board, (c). `surfaces.md` is the entry index; the
generic interface and the degradation rule live in `sks-context`
`references/harness.md`.

## (b) Execution ledger

- The ledger is the harness `todo_write` tool (observed): one entry
  per work item with statuses `pending`, `in_progress`, `completed`
  — complete only on read-back evidence, skipped with a reason when
  the item does not apply.
- Sessions persist as
  `~/.dsh/sessions/<encoded-cwd>/session-<uuid>/session.v4.jsonl.zstd`
  plus a `session.lock` (observed); the jsonl is the durable record
  (observed types: `turn/start`, `step/start`, `step/end`,
  `user/message`, `subagent/descriptor`, `model/selection`).

## (c) Work board

- No kanban or team store exists in the home (observed):
  `storages/` holds `workspace.json`, `session_projcache`,
  `remote_config`, CUA permissions, and forge-panel change requests.
  The goals ledger is the durable work queue instead:
  `create_goal(objective, max_goal_rounds)` declares it,
  `get_goal()` reads it back with its id and revision, and
  `update_goal` drives it with `action: edit`, `pause`, `resume`,
  `complete`, or `blocked` (observed). Goals survive across
  automatic continuation rounds.
- `update_goal` is revision-gated (observed): a stale revision
  returns a conflict instead of overwriting, and `blocked` marks the
  concrete blocker as `blocked_reason`.
- The agent tree is the second surface (observed): `list_agents`
  reads every reachable agent and `send_message` reaches any of
  them.
- The task tree decomposes a goal into checkable leaves (observed):
  `timeline_tree` starts or selects the goal's tree,
  `timeline_tasks` writes tasks in batches — id, title, parent
  edges, status pending, active, paused, blocked, done, or retired,
  done counts and weights — `timeline_pull` names the runnable
  leaves in priority order with blockers named, and `timeline_read`
  plus `timeline_reply` carry the plan, reports, and discussions.
  Parent edges gate the leaves; a leaf closes only when its gate
  passes and the read-back confirms it.
- Degradation per `sks-context` `references/harness.md`: dsh has no kanban, so
  the issue plus the ledger carry the work state; a long-running
  objective rides a goal.
