# Loop failure modes

Read this when an iteration shows churning, a verifier being gamed, a
quality-bar unit stalling, or a stop decision that feels like a guess.
`SKILL.md` keeps the signatures; this file carries the review checklist
and the recovery protocol.

## Review a loop against the five failure modes

Run the loop past each row; a hit means the loop misfires — fix the goal
or the gate, do not iterate harder.

| # | Failure mode | Review question (a hit = red) |
|---|---|---|
| 1 | Goal is a platitude → spins, burns budget | Can the exit condition be judged yes/no by a machine? |
| 2 | Verification is "looks right" → confident stop on a wrong answer | Is the judge the author of the work? Does the gate rest on deterministic rules? |
| 3 | Only "all checks pass" → checks get weakened to pass | Do boundary conditions ride alongside the done-criterion? |
| 4 | Clarification expected mid-run → never asked, guessed to the end | Is every ambiguity settled before the card is pulled? |
| 5 | Context the loop reads goes stale → faster looping, more errors | Who maintains the notes, docs and board the loop depends on? |

Judgment stays with the human: acceptance and the last switch are never
handed to the loop, and anything whose failure is unaffordable (landing
the wrong change, publishing, spending) keeps a human gate before the
action, not a patch after it.

## Recovery protocol

On spinning or a stalled quality-bar unit:

1. Freeze the loop — no further pull, no retry of the current unit.
2. Reduce scope to the failing unit: name the single check that fails.
3. Capture the failure context — the error output, the probe result, the
   diff — onto the card; a retry without it repeats the failure.
4. Replay with the acceptance criteria stated explicitly, or route the
   unit back to `sks-plan` when the maze itself is the problem (the
   decoherence signature).

## Generator-evaluator loop (quality-bar units)

For a unit whose exit is a quality bar rather than a decidable check:

- Two separate sessions: the generator builds to the spec; the evaluator
  scores the live artifact against a named rubric. The evaluator never
  fixes what it scores — a critic that also repairs grades its own
  homework.
- Feedback travels as an artifact the generator reads at the start of the
  next round, not as inline prose in a transcript.
- Iterate until the rubric's pass bar clears or the iteration cap fires.
  A plateau — three consecutive rounds with no score movement — stops the
  unit and flags it for a human; it does not burn more rounds.
- An evaluator that passes everything on the first round is too lenient:
  tighten the rubric (name the common failure patterns it must penalize)
  before spending another cycle.
- The loop simplifies as the underlying capability grows: every harness
  component encodes an assumption about what the worker cannot do alone;
  re-test those assumptions and strip what is no longer needed.
