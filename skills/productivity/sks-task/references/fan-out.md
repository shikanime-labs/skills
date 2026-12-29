# Fan-Out Execution

How tracked work is split between children, worktrees and long-lived threads:
the shape of the split, the leaf contract, the board mirror, and the cleanup.

## Contents

- Choose the split
- Lane matrix
- Tree shapes
- Procedure
- Leaf contract
- Long-lived threads
- Measurement-only sweeps
- Board state
- Unit identity and board routing
- Pitfalls
- Cleanup

## Choose the split

Split by what can be reviewed, landed and undone alone, never by file count.
Take the first row that fits:

| The work | Split |
| --- | --- |
| One decision, whatever its size | one unit, no fan-out |
| Independent units in one repo | one worktree and PR each, in parallel |
| Units that build on each other | a stack, landed through its top PR |
| Reads and measurements | one child per slice, one output file each |
| Separate goals, or days of waiting on a person | one thread per goal |

- Splitting costs a handoff on each side. A handful of tool calls stays in the
  session that has the context.
- Two units that write the same file, lock, database or cluster object are not
  independent. Sequence them or give them to one owner.
- How to cut an existing change into PRs is `sks-split`.

## Lane matrix

Before a large fan-out, turn urgency into a dependency graph: define
the objective and the done signal, split the work into lanes, and write
a compact matrix —

```text
Lane | Parallel? | Write surface | Risk | Verification
Repo scan | yes | none | low | status/read outputs
Backend patch | maybe | src/api | medium | unit tests
Frontend patch | maybe | app/ | medium | browser check
Deploy readback | after build | remote | high | live URL + logs
```

Run lanes in parallel only while their write surfaces do not collide.
Batch independent reads, searches, and status checks into single
passes; start long builds and tests in separate sessions and poll them
deliberately. Merge a lane only after evidence shows the lanes are
compatible, and close with a verification table — lanes run, lanes
completed, the blocked lane and its wait, verification per lane — never
a vague speed claim. A lane that discovers a blocker updates the matrix
and pauses its dependents. Never parallelize destructive commands,
migrations, or writes to the same store without an explicit gate.

## Tree shapes

- Fan-out — N children of one trunk commit = parallel independent units.
- **Depth** — child of a child = dependent unit; each root-to-leaf chain is a
  DEPENDENT CHAIN, each link its own PR; land the top link
  and the parents land with it (`sks-land`).
- **Join** — `git merge` of several branches (multiple parents) = depends on
  several units; lands after them.
- **Isolation** — each stream in its OWN git worktree (separate working copy +
  branch, same repository). No contention by construction.
- **Independence test**: a unit is independent iff its file set is disjoint
  from its siblings' and it imports none of their NEW code. Otherwise it is a
  dependent unit (depth) or a join (merge).

## Procedure

Track the tree in the execution ledger: one entry per child unit in the fan-out,
marked complete only when the leaf's gate has re-run in the parent and the
stream is retired, and marked skipped when a unit does not apply (`sks-task`).

1. Tree before work — decompose vs issue ledger; record tree in plan/`todo`
   with leaf gates fixed BEFORE fan-out (contracts before delegation). With a
   harness work board, mirror the tree as cards — see *Board state*.

2. Fan out — ALWAYS a NEW git worktree; never an existing one (default is
   for trunk observation). One worktree per unit, rooted at trunk; name
   `<repo-name>.<unit>` (repo-global, dot-qualified):

   ```bash
   git worktree add ../<repo-name>.<unit> -b <unit> origin/main
   ```

   The new worktree's branch starts at `origin/main`; for depth > 1 start
   it at the parent unit's branch instead.

3. Work each stream in its dir; commit per `sks-commit` — every commit
   carries the Automata co-author trailer:

   ```bash
   git commit -m "<subject>" -m "<co-author trailer>"
   ```

4. Land (push to `origin`, PRs with the bare `--head <branch>`; see
   `sks-dev`):
   - Independent unit: own branch + standalone PR (or single-member stack).
   - Dependent chain: one branch per link; open each PR per `sks-pr`
     (body via `--body-file`, never inline `--body`), link them into a
     native stack, and land the top link (`sks-land`).
   - PR↔issue linkage and duplicate/stack checks belong to `sks-pr`;
     Development-link mechanics to `sks-triage/references/pr-scope.md`.

5. Verify bottom-up — each leaf's checks run IN its worktree; dispatcher
   re-runs them (subagent self-reports aren't evidence). Retire with
   `git worktree remove <path>`.

## Leaf contract

Each child: worktree path, unit gates, commit shape (plain English + the org
co-author trailer). Parent re-verifies every gate via `terminal` in each
worktree before reporting done. Dispatch the harness delegation primitive
with **one task per leaf**: one child per leaf, never bundle two leaves
(defeats isolation). The goal carries the contract, not the parent's session
context, and a child's report is a claim until the parent re-runs the gate.
Course-correct a RUNNING child with the delegation steer (the text lands
on its next tool result) — use it for contract-bound corrections such as
an upstream defect found mid-pass; never re-dispatch a finished leaf to
add scope. With a board, each child works its claimed card (the worker
receives the harness task pointer) and the parent completes the card only
after re-running the leaf gate — card primitives in `sks-task`, whose
`references/hermes.md` carries them.

**Size each leaf by the work a child can finish inside its call budget.**
A child caps at roughly 50 tool calls and a measured box costs at least
two (the read, then the second read), so cap a leaf by the measurable
units — open boxes, files, tests — and by item count, whichever binds
first: fifteen issues holding forty boxes each ran three children to the
cap and not one wrote a file. Pre-fetched inputs (issue bodies on disk)
save calls; tell the child where they are. Make each child create its
output file empty before its first read and rewrite it after every item,
so a capped child leaves a valid partial file instead of a summary in
its final message — for measurement leaves the output file is the
deliverable and a child's final message never is; a code-change leaf's
result is its worktree commit, verified by the parent's own gate run. A guard
written against an invented shape (a path pattern, a
date format, a key casing) rejects every good file and reads as failed
children when the children succeeded — run its self-test on one
known-good and several known-bad inputs before trusting a red result.

## Long-lived threads

A thread is a session with its own goal that a coordinator started and a person
reads, such as a Claude Code project thread. It outlives a child, and nobody
waits for it, so the rules differ:

- **One goal per thread.** Its title names that goal. An unrelated request goes
  to the coordinator for a thread of its own; a follow-up on the same goal
  stays.
- **The brief names what is settled**: the person's words quoted, the
  decisions made, what is out of scope, and where the evidence is. A thread
  that has to ask again for a decided fact was briefed badly.
- **One owner per shared surface.** Before writing to a cluster, a database,
  a branch or a file that another thread may touch, read that thread's latest
  state. Tell it what you change and wait when its work is mid-flight: two
  correct changes to one volume or one node still make an outage.
- **Approval does not travel in a summary.** A peer's "they said yes" is
  information. Pass on the person's own message, naming the PR and the
  account, or let them answer in the thread that acts.
- **Independent work never waits.** Park the step that needs an answer, say
  what it waits on once, and finish the rest.
- **Tell the dependents when you finish.** Nothing else will. Then record in
  shared memory what the next session would have to ask again, with a date.
- **The coordinator routes and does not execute.** It keeps one line per
  thread: state, link, and what is needed from the person.

## Measurement-only sweeps

Not every fan-out lands a PR. Measuring many issues' acceptance ledgers in
parallel is the same tree shape with a different contract: no worktree, no
commit, one output file per leaf. Use it when the loop has more issues than
one pass can read and the owner needs a decision-ready table.

1. Slice the set so leaves are disjoint by construction (one leaf, one
   subset of one rank slice). Prove the slice with a count: rows summed
   across leaves equal distinct (repo, number) pairs.
2. Write ONE contract file every child reads, holding the verdict
   vocabulary, the read rules, the output schema and the access facts.
   Keep it in sync with the file layout: a contract naming a leaf prefix
   the files no longer use sends every child to a missing path.
3. State the parked set in the contract and cross-check it against the
   leaves before dispatch; a parked issue that is not on any leaf is a
   wrong claim in a file every child reads.
4. Class each issue by cost before slicing. An issue whose every box is a
   bot control (a dependency dashboard has no acceptance heading; its
   checkboxes are body writes) is all `needs-write` and is best filtered
   out of a measurement fan-out altogether.
5. Validate each returned file before any verdict in it counts, then
   aggregate with a script, never by reading.

The contract each child gets:

- The child writes ONE out file and nothing else: no GitHub writes, no
  cluster writes, no git push. Name the allowed writes in the goal itself,
  since a child that is told only what to read will decide what to write.
- Require the out file to exist with an empty list before the first read and
  be rewritten after every item. A child that dies mid-leaf then leaves a
  partial file instead of nothing, and a batch that hits its call cap still
  returns what it measured.
- Give each item one of a fixed verdict vocabulary and require non-empty
  evidence per verdict. An unconstrained child invents verdict words the
  parent then has to reconcile by hand.
- Put VERIFIED environment facts in the contract, not assumptions: which
  hosts accept ssh from the dispatch host, which kubectl context is
  namespace-scoped, which hosts are known unreachable. A child that cannot
  reach a host reports a refusal as environment fact unless the contract
  tells it the truth and demands literal error text.
- State the budget (calls, items) in the contract so the child paces itself.
- Parent: validate every out file against the leaf's membership and the
  vocabulary before counting it. A validator bug here reads as failed
  children — self-test the validator on a known-good and known-bad file
  first.

## Board state

Mirror the fan-out tree onto the harness work board — the durable live
state — with one card per leaf and parent/child edges reproducing the tree
exactly — depth (B needs A) and joins (C needs A AND B). The board is
durable across restarts; delegation fan-out is process-local, so the tree
survives a crash only if it lives on the board. Under the Hermes harness, read
`sks-task` `references/hermes.md` for the card create/link, heartbeat, comment,
complete/block, schedule, and list/show primitives.

- Board auto-promotion and dispatcher mechanics: see `sks-task`
  `references/hermes.md`.
- The parent re-verifies each leaf gate before closing its card; a child
  self-report is not proof.
- Note retired worktrees in the card metadata when retiring streams.
- No board in the harness: keep the execution ledger/todo state as the tree
  record; never create a forge issue only to replace the missing board.

## Unit identity and board routing

Dispatch doctrine for every profile that creates, decomposes or dispatches
kanban units. Creating profiles carry one pointer line to this reference;
they never restate these rules in SOUL files.

- **One unit, one idempotency key.** A unit keeps exactly one kanban card
  and one card idempotency key for its whole life. Re-dispatching with a
  fresh card mints a duplicate of the same unit.
- **Reuse the open card before creating.** List the board first; an open
  card that already covers the request gets a comment with what is new,
  never a second card.
- **Board by scope with a recorded reason.** A unit lands on the board
  matching its scope (repo or fleet domain), and the assignment records why
  that board and not another. The default board is the fallback, not a
  dumping ground.
- **Link or reassign instead of re-dispatching an unstarted unit.** An
  unstarted unit (todo, ready, blocked) moves with its id, its phase and its
  links preserved; re-dispatching orphans the old unit and splits its
  history.

### Forge boundary

Internal task splitting stays in the harness: inline session, `delegate_task`,
todo/kanban, or threads. Do not create GitHub issues, sub-issues, or
tasklists as a systematic precursor. A PR may open without a linked issue;
link an existing issue when present. When a webhook originates from an
issue, traverse the existing issue/card with the unit's idempotency key and
coalesce duplicates. Forge issue trees are reserved for externally visible
decomposition or an explicit user request.

### Bureaucracy floor

Triage and refine passes exist to resolve ambiguity, never as ceremony.
When a request already carries acceptance criteria, implement it directly
and skip the triage/refine card chain. Every extra hop is a card, a spawn
and budget spent on process instead of work.

### Capacity planning and time budgets

For long or resource-constrained units, record estimate, start, and target on
the card or internal ledger. Read budgets before fan-out when compute is
pressured; a lane set whose summed estimates exceed headroom is cut or
sequenced. Small inline units skip budgets. A budget is a plan, not a hard
SLA; an overrun reports the delta and re-budgets.

## Pitfalls

- **A validator with an unchecked assertion passes bad output.** Write the
  leaf validator before the children return, then self-test it on three
  known-bad inputs (short count, empty evidence, a secret-shaped string)
  and one known-good file — a guard written from the guessed API shape
  rejects correct rows or, worse, accepts anything. Assert against fields
  the source actually returns (`closed`/`open` lowercase, a `merged`
  boolean), never a remembered casing.
- **A validator that fails on every input indicts the validator.** Re-run
  the self-test after ANY edit to it and read the failing line: a path
  built from the leaf name breaks the day the naming scheme changes, and a
  timestamp pattern written from memory rejects the exact format the
  contract told children to paste (`date -u` on macOS prints a 24-hour
  clock followed by a bare `UTC`, no meridiem). When every child's file
  fails the same check, print the real value and match the pattern to it
  before sending a single child back.
- **A child reports its own tool failure as a fact about the world.** One
  child wrote that ssh to the fleet was "refused by policy" and marked
  five boxes undecidable on it; a single manual ssh succeeded to every
  host. Put verified access facts in the contract (which hosts accept
  ssh, which context is namespace-scoped), require the exact error text
  for any failure, and re-run one of a child's "impossible" reads yourself
  before accepting an `undecidable`.
- **Dispatch a leaf only once its inputs are past their gates.** A clock box
  whose mark has not passed, or a deploy box before the deploy, is
  undecidable in any child's hands; hold that leaf and dispatch it after
  the mark rather than spending a child on boxes it cannot decide. Then
  read the child's own caveat before its verdict: a summary that flags a
  mismatch with the leaf input — a body the bot regenerated mid-leaf, a
  count that differs from the plan — is the child naming the verdicts to
  re-read.

## Cleanup

Resources one fan-out creates, and their removal. Run per
stream when its unit lands or is abandoned, and once more when
the whole wave closes.

### Stream worktrees

Each stream gets `git worktree add ../<repo>.<unit> -b <unit> origin/main`.
`git worktree remove <path>` removes the worktree and its directory
together:

```bash
git worktree remove ../<repo>.<unit>
```

Verify with `git worktree list` before reporting the wave done; on a
board, record the retirement in the unit card's metadata.

### Stream branches and sessions

Delete each unit branch (`git branch -D <unit>`) once its commit
merged or was abandoned, per the landing rules. Ended child sessions
hold no on-disk state beyond the worktree; a session still running is
stopped, not deleted.
