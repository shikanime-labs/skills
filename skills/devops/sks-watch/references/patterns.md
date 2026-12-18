# Watch Patterns

Each pattern maps to `scripts/watch.py` flags and the runner skill that
owns the follow-up. The script reports the terminal state; the runner
acts on it. Procedures are never restated here.

## Merge watch

Pull request to merged, then the landing discharge: tick the issue
ledger from live probes, close with evidence, flip the board card,
retire the unit workspace. Flags: `--pr N --until MERGED`. Runner:
`sks-land`.

## Checks watch

A check run to a conclusion before arming auto-merge or flipping a PR
ready. Flags: `--run ID`. Terminal failure routes to `sks-converge`
for reconciliation; terminal success routes to `sks-pr-ready`.

## Queue watch

The merge queue enqueues an approved PR — the entry position is the
live state; watch the PR state itself, since the queue owns the
transition. Flags: `--pr N`. Runner: `sks-land`.

## Issue watch

An issue to closed when another actor owns the landing. Flags:
`--issue N`. Runner: the skill that delegated the wait.

## Bounds

Interval 30s and timeout 1800s are the defaults; long queues take a
higher timeout, never an unbounded one. A timed-out watch exits 2 and
reports the last seen state — the caller re-arms with fresh eyes, it
never loops blind.
