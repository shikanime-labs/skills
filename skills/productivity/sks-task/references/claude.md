# sks-task: Claude Code reference

The Claude Code implementation of the task surfaces — the execution
ledger, (b), and the work board, (c). `surfaces.md` is the entry
index; the generic interface and the degradation rule live in
`sks-harness` `references/harness.md`.

## (b) Execution ledger

- The ledger is the in-session todo list (docs): one entry per work
  item with pending, in-progress, and completed states — complete only
  on read-back evidence, skipped with a reason when the item does not
  apply. A headless run carries no interactive todo surface: the
  issue's acceptance tasklist is the ledger there.
- Sessions persist as
  `~/.claude/projects/<escaped-cwd>/<session-id>.jsonl` (observed);
  the jsonl is the durable record.

## (c) Work board

- No kanban or goal store exists in the home (observed): degradation
  per `sks-harness` `references/harness.md` — the issue plus the
  ledger carry the work state. There is no board and no
  continuation-round goal: a long-running objective is cut into units
  the issue tree tracks, and each unit proves its own gate.
