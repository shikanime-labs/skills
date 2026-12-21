# sks-task: AutoClaw reference

The AutoClaw implementation of the task surfaces — the execution
ledger, (b), and the work board, (c). `surfaces.md` is the entry index;
the generic interface and the degradation rule live in `sks-harness`
`references/harness.md`.

## (b) Execution ledger

- `session-goals.json` in the state home holds `goals` keyed by session
  key `agent:<agentId>:<hash>` — one goal per session, the ledger entry
  per work item.
- Fields observed: `schemaVersion`, `id`, `objective`, `status`
  (`active` / `blocked` / `complete`), `brief`, `progressSnapshot`,
  `lastStatusNote`, `blockedAt`, `completedAt`, token counters.
- `goal-mode-sessions.json` lists the sessions currently running in goal
  mode (`sessions` + `agents` maps).

## (c) Work board

- `agent-team-sessions.json` is the team registry: `{sessions, agents,
  runs}` — `sessions` maps team session keys, `agents` the member agents,
  `runs` the active team runs. Team runs are the board.
- Per-agent state lives under `agents/<id>/` (`agent/`, `sessions/`,
  `workspace/`).
- No card graph exists: dependency wiring and joins ride the issue plus
  the goals ledger (the degradation rule of `sks-harness`
  `references/harness.md`).
