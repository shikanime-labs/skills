---
name: sks-iterate
description: >-
  Use when running a board-driven work loop: pull the next card, apply the
  coordination ladder, and stop only when done or blocked, or to raise a
  question or a finding that may derive work.
version: 0.5.1
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: direct
    depends_on:
      - sks-comment
      - sks-delegate
      - sks-dev
      - sks-investigate
      - sks-issue-refine
      - sks-land
      - sks-milestone
      - sks-plan
      - sks-project
      - sks-task
  hermes:
    tags:
      - workflow
      - loop
      - board
    related_skills:
      - sks-plan
      - sks-hypothesis
      - sks-project
      - sks-delegate
      - sks-task
      - sks-investigate
      - sks-dev
      - sks-release
      - sks-harness
      - sks-comment
      - sks-issue-refine
      - sks-land
      - sks-milestone
platforms:
  - linux
  - macos
  - windows
---

# Iterate

Board-driven work loop: read the board (`sks-project`), pull the next card,
run it through the coordination ladder, close the iteration with a status
block, repeat. `sks-iterate` owns only what no existing skill owns — the
loop, its stop conditions, and the per-card ladder application. The unit
lifecycle is `sks-dev`'s; the board is `sks-project`'s; neither is restated
here.

Entry gate: `sks-plan` ran to done — the loop consumes a planned, boarded
milestone. An empty board or an unplanned backlog routes back to `sks-plan`,
never into improvised card pulls. An approved plan whose issue, triage fields
and board card were never materialized is NOT done: apply those writes before
the first pull. Pulling an unboarded card turns a planning decision into an
improvised card.

## Plan lookup

Before working an item, read the `sks-plan` that produced it and use its unit
table and dates. The plan owns Start date and Target date; never replace them
with a guess. If no plan exists, say so and route the item back to `sks-plan`
before proceeding.

## Invoked with no target while a card is in flight

`/sks-iterate` with no argument names no card. When the session already holds
an in-flight unit, do not pull a fresh one and do not invent one: name the
card that is open, read the board to confirm it is the rightmost active one,
and continue it. Read the board before continuing — an in-flight card whose
column another session moved is no longer the pull. Report the card id in the
status block so the loop is visibly bound to the board, not to the chat.

## A bare number is an unresolved reference

"continue N" / "land N" / "what about N" names a number, not a repo or a
type. Resolve it across the whole candidate space before reporting
anything — the issue or PR itself, a title-and-body search, and the branch
names (the commands live in `references/github.md`):

- The per-type views each 404 on the other type — the PR view on an issue,
  the issue view on a PR — and hide half the space. The unified issue read
  returns both; a PR shows a non-null pull-request pointer (the endpoints
  are in `references/github.md`).
- Numbers are per-repo and collide across them: the same number is a merged
  PR in one repo, an open epic in another, and a closed request in a third.
  Enumerate every org repo the user works in, under every `gh` identity in
  use, before concluding a number does not resolve.
- An epic is a parent issue with sub-issues; its real work is the children
  and their linked PRs. Read the sub-issue tree and each child's linked PRs —
  the in-flight unit is usually a child's open PR, not the parent.
- Name the resolved target back to the user before acting on it: repo,
  number, type, title, state. A wrong-repo resolution costs a full round
  trip, and the user's correction is the only signal it was wrong.

## A re-pull is not a re-derivation

Before running a pulled card's ladder, read the card's comments: a prior
session may already have converged the investigation and parked a decision
request. The correct re-pull move is to re-verify the premise with cheap
probes (hash comparisons, grep at current HEAD — never secret material in
output), bump any pending decision with fresh decision-relevant evidence as
a comment, and stop at the same gate. Never re-run a converged
investigation or post duplicate findings — the directed-value bar in
`sks-comment` fails them.

Signature that a card is in this state: it sits in a parked column
(`Todo`/`Backlog` depending on the board's live schema), but the issue has
reviewer-bot comments ending in a "Decision needed" request — the card
is parked on the org owner, not on the loop.

## When to Use

- "Keep working the board" / "take the next cards" — run the loop.
- One card is done and the session should continue to the next.
- A re-pull after a session boundary — the card may already be converged
  (above) or landed (see the stale-card rule in the loop).
- Not for a single unit — that is `sks-dev` straight, no loop.

## The loop

1. Pull. Read the board (`sks-project`) and pass its admission gate
   before taking any card. Take the next card from the
   rightmost active column — the board is the tactical plan; this skill
   never picks work another way. With a harness work board, pull per
   Durable pull; the same ledger gate applies, and
   so does the admission gate, counted on the board.
   - A card is a pull candidate only when its
     ledger shows why the work was accepted: a confirmed hypothesis verdict,
     a root cause, or a stated decision on the issue or its parent. A card
     whose justification is missing is routed back to `sks-hypothesis`,
     never onto the ladder.
   - Run `scripts/board-pull.py <org> <project#> <out.json>` before every
     pull and again before closing an iteration. Exit 0 means every card was
     read; never pull on exit 3, a partial read. `LEDGER=1` adds each
     non-Done card's last comment, `blockedBy` and body boxes: run that form
     before naming a next card.
   - A merged PR or a closed issue under an active card is stale board
     state, a verification pass and not a pull. Never re-derive or re-open a
     landed unit, and never pull fresh work while a verified-complete card
     still sits in the active column.
   - When another session owns every card in the rightmost column, descend
     to the next column.
   - Read `references/board-pull.md` when parsing the pull's output, writing
     a column move, discharging a stale card, or descending a column.

2. Route. Defect cards go through `sks-investigate` first (root cause +
   proposal in issue comments settles the ledger; the investigation emits
   its own summary block). Every card then takes the ladder: one card takes
   `sks-delegate`; independent cards run together through `sks-task` fan-out.
   The gate is on the ISSUE, not in private state: a card routes to the
   ladder only after its acceptance ledger is settled in the issue's
   comments. A defect card also needs its root cause and fix decision
   there. A defect PR opened ahead of that record inverts the order
   (`sks-issue-refine` settles the ledger, then `sks-dev`).

3. Run. The unit itself is `sks-dev`'s lifecycle, end to end — this
   skill never re-derives it. Milestone-scoped units: `sks-milestone`.
   The git, `gh` and shell rules that bite mid-unit (stale worktrees,
   branch proofs, masked writes, `gh` field and list quirks, CI state
   reads) live in `references/toolchain-pitfalls.md`. Read it when a git/gh
   command misbehaves mid-loop, and before the first branch or push of a
   unit.

4. Close the iteration. One status block per iteration: card taken,
   unit outcome, evidence links (PR, issue). Park BLOCKED cards with the
   rationale on the card, not in prose.

5. Stop or repeat. Stop when a stop condition fires (below). Otherwise
   pull again without asking for permission.

## Stop conditions

Four conditions end the loop — any one of them:

- **Rightmost active column empty.** The board holds no more actionable
  cards.
- **BLOCKED card parked with rationale.** The next card is blocked; park it
  (`sks-project`) with the blocker on the card and stop.
- **Iteration budget exhausted.** The user-set card count (or time budget)
  is spent; report where the loop stands.
- **Admission refused.** The gate refused the next card: the board or the
  agent's board profile sits at the admission limit. Report `BLOCKED`
  naming the gate, the count and the active unit that must land first;
  the refused card stays where it is.

Two conditions suspend the loop instead of ending it. Each stops the loop to
ask, with the evidence gathered so far and the card it holds:

- **A decision only the user can make.** Ask it as one question.
  The finding behind the question carries the same weight as the question:
  re-read it before asking. A decision escalated on one sample gets the owner
  choosing against a state that already moved, and a close proposed on a
  quiet reading that the next read breaks costs a public correction on the
  issue. Re-read the figure, run the card's acceptance boxes with their
  literal commands, and put both readings in the question — an owner who is
  told the loop is intermittent decides differently from one told it ended.
- **A finding that may derive work beyond its card.** A review finding or an
  investigation that exposes a defect in a sibling skill, card or plan is
  neither absorbed into the current unit nor filed unasked: report the
  finding, its evidence and the work it may derive, then ask whether to
  derive it. A steer the user asked for is not a finding: it is already
  decided.

A decoherence signature stops the card, not the budget: when a unit's
ledger keeps growing because each fix reveals a new locally-valid
fix, stop and re-scope through `sks-plan`'s incoherence gate instead
of iterating inside the maze.

Do not stop for anything a read of the board, the plan, or the issue ledger
can settle: resolve it and continue. A check-in that needs no answer is not
a stop condition.

## Loop failure modes

The board loop has characteristic ways to misfire; each is a stop-and-fix,
not a reason to iterate harder. Read `references/loop-failure-modes.md`
when an iteration shows any signature below.

- **Spinning.** Iterations repeat without the board moving: the same root
  cause retried, the same fix re-derived. Freeze the loop, reduce scope to
  the failing unit, and replay with the acceptance criteria stated
  explicitly. A retry that carries no new information — no captured error
  context, no new probe — is churn, not progress.
- **Verifier gaming.** The ledger's checks are satisfied by weakening them:
  loosened asserts, swallowed errors, a deleted failing test. The boundary
  conditions ("what this unit must NOT do") ride alongside the
  done-criterion, and the judge of a unit's gate is never the unit's
  author. A goal that cannot be judged yes/no by a machine never passes —
  or passes at random; "make it good" is not a ledger box.
- **Wrong answer run to completion.** A clarification that only exists
  mid-run never gets asked: the unit guesses and carries the guess to the
  end. Front-load every clarification before the card is pulled; a guess
  where a decision was needed is a stop, not a continuation.

## Quality-bar units

When a unit's exit is a quality bar rather than a decidable check, run
generator and evaluator as separate sessions: the evaluator scores the
live artifact against a named rubric and never fixes what it scores; the
generator reads the feedback as an artifact and rebuilds. Iterate until
the bar clears or the iteration cap fires — a plateau, three rounds with
no score movement, stops the unit and flags it instead of burning more
rounds. An evaluator that passes everything on the first round is too
lenient: tighten the rubric before spending another cycle.

## Durable pull: harness board

The loop pulls its next item from the harness work board — the durable
work queue that survives restarts; `sks-harness` Board substrate owns the
card lifecycle doctrine. When the harness has no board, degrade
gracefully and keep pulling from the `sks-project` board.

- **Pull.** Read the board list and take the highest-priority `ready` card
  once the admission gate passes on the board count; the card detail plus
  its comment history is the ledger read before the ladder. A card stays
  in `todo` until every parent reaches `done`, then auto-promotes to
  `ready`; the gateway dispatcher claims ready cards and spawns the
  assigned profile in an isolated worktree. Inter-unit dependencies are
  parent/child edges. Read
  `sks-task` for the list/show/link primitives of the harness in use.
- **Run.** The worker receives the harness task pointer naming its claimed
  card; heartbeat long units and leave notes that must survive across
  worker runs (primitives in `sks-task`).
- **Close.** Complete the card with the evidence in metadata, or block it
  with a kind and reason for a structured stall — a child self-report is
  not proof. Primitives in `sks-task`.
- **Time gates.** An item waiting on a time or an external event is parked
  in `scheduled` and resumes on its own — instead of being re-polled on
  every tick of the loop. Primitive in `sks-task`.

## Stacked work mid-loop

A follow-up that depends on a card already in flight is a new unit on a
stacked branch, not an addition to the open PR: branch from the approved
commit and open a stacked PR (`sks-dev`). The loop does not wait for the
parent to merge before starting it. It continues down the board, and lands
the stack top first when every link passes its gates (`sks-land`).

## Milestone end

When the loop empties a release milestone's board: close its milestone
(`sks-milestone`) and hand the release cut to `sks-release` — RC first when
main is ahead but validation is unproven. The loop does not cut releases
itself.

## Pitfalls

Loop discipline: one status block per iteration, not per phase; a stop
that is really a question — ask once with the evidence and the card it
holds, then wait; never re-derive the lifecycle, `sks-dev` owns it. A
go-ahead on a gate binds to the option you recommended, not the cheapest
one. A git or `gh` command that misbehaves mid-loop: read
`references/toolchain-pitfalls.md` before improvising around it.

Board, gate, and ledger failure modes — stale cards, parked gates,
retracted pulls, column moves that answer nothing, scratch checkouts,
project-number collisions, dispatcher notifications, heartbeat
freshness, claim-aware block, cancel briefings: read
`references/board-pitfalls.md` before improvising around one.

Loop-level failure modes — spinning, verifier gaming, wrong-answer-to-
completion, quality-bar stalls, and the recovery protocol: read
`references/loop-failure-modes.md` before iterating harder on a
misfiring loop.

## Verification

Per iteration the card moved and the evidence exists: the issue's state
and comments, and the linked PR's state and URL, read back live (the
commands live in `references/github.md`).

Done when: every pulled card is landed, parked BLOCKED with rationale,
carried as a stacked unit, refused by the admission gate with the card
left in place, or the budget expired with the standing report
stating which. For cards worked from the harness board, apply the Close
rule in Durable pull: verify the completion metadata against the real
artifacts before completing the card (primitive in `sks-task`, whose reference
for the harness in use carries it).

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-project` — the board this loop reads.
- `sks-plan` — the strategy plane upstream of this loop; an empty board
  with an unconverged backlog routes back there.
- `sks-dev` — the unit lifecycle each card runs, and the owner of the
  stacked-branch rule.
- `sks-land` — landing a stack, top link first.
- `sks-delegate` / `sks-task` fan-out — the ladder rungs.
- `sks-investigate` — defect routing before the ladder.
- `sks-milestone` / `sks-release` — milestone close and the release cut at
  milestone end.
- `references/board-pull.md` — reading the board dump, column moves, stale
  cards, and descending a column.
- `references/github.md` — the `gh` reads and writes the loop defers:
  bare-number resolution, linked PR and issue reads, byte-exact ledger
  ticks, the per-iteration read-back.

## Cleanup

Resources one loop iteration creates, and their removal.

### Unit worktrees

Units run through `sks-delegate` or `sks-task` fan-out worktrees.
When a unit lands or is abandoned, remove its worktree per
that skill's cleanup (`git worktree remove` plus `git branch -D`
of the branch). A leftover worktree from a finished unit is
garbage, whatever its name suggests.

### Scratch files and checkouts

Probe scripts and scratch checkouts live in the session scratch
dir. Remove the ones this iteration created once their verdict
is recorded. Never trust a scratch checkout by directory name
when deciding it is yours to delete — confirm from content (the
scratch-checkout rule in Pitfalls).
Commits the loop created are deliverables, not cleanup: they
leave through the normal landing path or not at all.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-task` for the ledger toolset of the harness in use.
