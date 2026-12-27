# sks-task: Mistral Vibe reference

The Mistral Vibe implementation of the task surfaces — the execution
ledger, (b), and the work board, (c). `surfaces.md` is the entry index;
the generic interface and the degradation rule live in `sks-harness`
`references/harness.md`.

## (b) Execution ledger

The ledger is the `todo` tool of the Vibe toolset (`read` / `write`
actions), under the common rule of `sks-harness` "Execution ledger".

## (c) Work board

Vibe has no board primitive — no kanban, goals, or team store. Sessions
under `~/.vibe/logs/session/` and the session list are the closest
registry of live work. Degradation per `sks-harness` `references/harness.md`:
the issue plus the ledger carry the work state; record the no-op.
