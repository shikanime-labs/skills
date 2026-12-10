---
name: sks-iterate
description:
  "Use when running a board-driven work loop: pull the next card, apply the
  coordination ladder, and stop only when done or blocked, or to raise a
  question or a finding that may derive work."
version: 0.4.0
author: Automata
license: Apache-2.0
metadata:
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
      - sks-async
      - sks-investigate
      - sks-dev
      - sks-release
      - sks-context
      - sks-comment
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
type. Resolve it across the whole candidate space before reporting anything:

```bash
gh api repos/<o>/<r>/issues/<N> --jq '{title,state,pull_request}'
gh pr list --repo <o>/<r> --state all --search '<N> in:title,body'
git ls-remote --heads https://github.com/<o>/<r>.git | grep <N>   # branch names
```

- `gh pr view <N>` 404s on an issue, and `gh issue view <N>` on a PR — the
  per-type commands hide half the space. The unified `issues/<N>` endpoint
  returns both (`pull_request` is non-null for a PR).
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

1. **Pull.** Read the board (`sks-project`) and pass its admission gate
   before taking any card. Take the next card from the rightmost active
   column — the board is the tactical plan; this skill never picks work
   another way. A card is a pull candidate only when its
   ledger shows why the work was accepted: a confirmed hypothesis verdict,
   a root cause, or a stated decision on the issue or its parent. A card
   whose justification is missing is routed back to `sks-hypothesis`,
   never onto the ladder. When the harness has a kanban board, the pull is
   `kanban_list` → the highest-priority `ready` card (see Durable pull); the
   same ledger gate applies, and so does the admission gate, counted on the
   kanban board.

   `scripts/board-pull.py <org> <project#> <out.json>` reads every page and
   prints `cards: N / total M` — exit 0 only when N equals M, exit 3 on a
   partial read (never pull on one). Run it before every pull and again
   before closing an iteration, so the status block is bound to the board
   as it is now, not as it was at entry. `LEDGER=1 scripts/board-pull.py …`
   adds, for every non-Done card, its last comment, `blockedBy` and
   ticked/open body boxes in one pass — run that form before naming a next
   card (its JSON output is page-level JSONL — one full GraphQL document
   per line, NOT one card per line; parse line by line and merge every
   page's `nodes` — the dump can also arrive as a single line holding a
   JSON array of page documents, so check the top-level shape before
   indexing; the `cards: N / total M` summary goes to stdout, not
   the file — and the ledger text as authoritative). The per-card record
   carries `status` as a direct `{name}` dict (read `status.name`, the
   column) and `queue.name` (the queue, e.g.
   `Blocked`/`In review`) — read those keys, not `last`/`boxes`; a `None`
   from the wrong key is a void read, never "no ledger". **Never hardcode
   a column name in a reader — print the Status distribution first, then
   filter on the exact string it prints.** A sibling can rename or
   restructure columns between pulls (`Todo` → `Backlog`, a `Ready` column
   added, a lowercase `In progress`); a filter on yesterday's spelling
   prints zero in every column, which reads as an empty board until the
   distribution shows every card present. Read the option list fresh when
   writing a column move — `projectV2(number:N){ field(name:"Status"){ ...
   on ProjectV2SingleSelectField { options{ id name } } } }` (an `options`
   field directly on `projectV2` does not exist). A single
   `items(first: 100)` read on a larger board drops the NEWEST cards (the
   steered and in-flight ones) and prints a board that ends in `Todo`
   while `In Progress` is populated; when paginating by hand pass the
   cursor only from the second page on (`-f end=` with an empty string
   fails validation), read Status/Queue through aliased
   `fieldValueByName`, and write with
   `updateProjectV2ItemFieldValue(input:{... value:{singleSelectOptionId:}})`
   — never a flat `singleSelectOptionId:` argument. **A merged PR or a
   closed issue under an active card is stale board state — the unit
   landed and nobody flipped the card — and it is a verification pass, not
   a pull.** Resolve each card's linked PRs (`pulls/<n>` state + merged)
   and its issue state; verify the landed artifacts against the issue's
   remaining ledger boxes with live probes (never the PR body's own
   claims), post the discharge evidence, tick the boxes, flip the card to
   Done, and only then take a real pull. Never re-derive, re-implement, or
   re-open a landed unit, and never pull fresh work while a
   verified-complete card still sits in the active column. Write the move
   through `updateProjectV2ItemFieldValue`, and read the item back through
   `fieldValueByName(name:"Status")` before naming the next card. The
   item id comes from the board pull, matched by repo and issue number —
   never from memory or the previous unit's write: a guessed `PVTI_…` is
   rejected `NOT_FOUND` (harmless, a wasted call), but a remembered one
   for a different card moves the wrong card. **When every card in the
   rightmost column is owned by another session** (a PR or a ledger
   comment landed under the shared login in the last minutes), that
   column is not the pull — descend to the next column and ledger-read
   its candidates in one batch. Deselect out loud: a card with a
   sibling's open PR is mid-flight and a pull there collides; a card
   whose boxes are all ticked is a closure gate nobody chose; a card the
   operator parked ("not now") stays parked. The first Todo candidate
   whose ledger holds no gate and whose mechanism the live cluster still
   shows is the pull. Check it for a sibling fix first (`git log -S` on
   the exact rule or object name against `origin/main`) and read the live
   object — a half-landed card (one of two named objects already fixed by
   an earlier PR) is a smaller unit than the body implies. **A card whose
   ledger holds a decided branch but no unit, or a clock (soak, backup
   window, 24h restart-free) that has since elapsed, is a
   ledger-discharge candidate: read the live object BEFORE routing to
   investigate.** The fix often lands through another vehicle (a node
   generation, a sibling PR, the operator) and nobody ticks the boxes —
   the iteration is then one `kubectl` read, boxes ticked from it, issue
   closed, zero repo changes. Reasoning from the ledger alone routes a
   fixed defect back through a root-cause investigation that was already
   done.

2. **Route.** Defect cards go through `sks-investigate` first (root cause +
   proposal in issue comments settles the ledger; the investigation emits
   its own summary block). Every card then takes the ladder: one card →
   `sks-delegate`; independent cards run together → `sks-async`. The gate
   is on the ISSUE, not in private state: a card routes to the ladder only
   after its acceptance ledger is settled in the issue's comments. A defect
   card also needs its root cause and fix decision there. A defect PR opened
   ahead of that record inverts the order (`sks-issue-refine` settles the
   ledger, then `sks-dev`).

3. **Run.** The unit itself is `sks-dev`'s lifecycle, end to end — this
   skill never re-derives it. Milestone-scoped units: `sks-milestone`.
   **A jj workspace that reports `The working copy is stale` after a
   sibling's rebase bumped the operation log is not yours to refresh** —
   `jj workspace update-stale` there rewrites a checkout another session
   may be mid-push on. Create the unit's workspace from a checkout that
   reads fresh instead, prove parentage from the revset (`jj log -r @-`
   prints the main tip; compare on a fixed prefix, the same width both
   sides), and leave the stale one for its owner.
   **Write every non-trivial shell command as a script file before running
   it.** Inline one-liners break on the tool's own quoting three ways that
   each cost a round trip: double quotes inside `python3 -c` f-strings, a
   `$(…)` whose inner command carries a quoted revset, and a jj template
   with an unquoted `()` (a real bash syntax error, not a wrapper quirk).
   A `.py` or `.sh` in scratch runs first time; `read_file`-verify the
   template strings are single-quoted.
   **A verification script under `set -euo pipefail` must not assert
   expected-zero with `grep -c`.** `grep -c` exits 1 when the count is 0 —
   the exact outcome a "want 0" check hopes for — and pipefail turns that
   into a script death between the check and the next step, so the run
   aborts on success. Count with `awk '/pattern/{n++} END{print n+0}'`, or
   append `|| true` to the count line only (a count is a read, never a
   write, so masking it breaks nothing).
   **Run long remote operations detached on the remote host, not as a
   foreground ssh command** — `nohup <cmd> >/tmp/<log> 2>&1 & echo pid=$!`,
   then poll the pid and log from a later call. The local terminal tool
   kills a foreground command at its timeout cap, and the ssh session
   teardown takes the remote child down with it — a store GC or rebuild
   restarted from zero on every retry.

4. **Close the iteration.** One status block per iteration: card taken,
   unit outcome, evidence links (PR, issue). Park BLOCKED cards with the
   rationale on the card, not in prose.

5. **Stop or repeat.** Stop when a stop condition fires (below). Otherwise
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
  agent's kanban profile sits at the admission limit. Report `BLOCKED`
  naming the gate, the count and the active unit that must land first; the
  refused card stays where it is.

Two conditions suspend the loop instead of ending it. Each stops the loop to
ask, with the evidence gathered so far and the card it holds:

- **A decision only the user can make.** Ask it as one question.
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

## Durable pull: harness kanban

The loop pulls its next item from the harness kanban board: a durable work
queue that survives restarts while in-process delegation does not. This is the
durable multi-agent default alongside the `sks-project`
board — the existing board mechanism above stays intact; when the harness has
no kanban, degrade gracefully and keep pulling from it.

- **Pull.** `kanban_list` and take the highest-priority `ready` card once
  the admission gate passes on the kanban count; `kanban_show` plus its
  `kanban_comment` history is the ledger read before
  the ladder. A card stays in `todo` until every parent reaches `done`, then
  auto-promotes to `ready`; the gateway dispatcher claims ready cards and
  spawns the assigned profile in an isolated workspace. Inter-unit
  dependencies are edges: `kanban_link(parent, child)`.
- **Run.** The worker receives `HERMES_KANBAN_TASK` pointing at its claimed
  card. Call `kanban_heartbeat(task)` during long units so the dispatcher
  knows the worker is alive; write notes that must survive across worker runs
  with `kanban_comment`.
- **Close.** `kanban_complete(summary, metadata)` with the evidence —
  changed_files/findings go in metadata — or `kanban_block(kind=dependency|
  needs_input|capability|transient, reason)` for a structured stall. A child
  self-report is not proof: verify the artifacts before completing the card.
- **Time gates.** An item waiting on a time or an external event goes to
  `kanban_schedule` — it parks in `scheduled` and resumes on its own — instead
  of being re-polled on every tick of the loop.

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

- **Re-read the plan's writes before applying them.** A plan whose boarding,
  triage fields and dependency edges were already landed is a no-op: verify
  with targeted reads, report it as already applied, and start the loop
  instead of replaying mutations. Replaying a plan into an already-boarded
  set duplicates writes and can trigger the project board's bulk-mutation gate.
- **Do not re-derive the lifecycle.** The phase table lives in `sks-dev`;
  restating it here is the wrapper-skill defect the fold precedent rejects.
- **A card worked without a clear justification is an open loop.** When the
  loop already ran a card whose ledger never showed a verdict, a root cause
  or a decision, the unit is not accepted: report the gap in the status
  block and route the card to `sks-hypothesis` before any further pull.
  Rebuilding the justification after the build is the waste the gate
  exists to prevent.
- **A parent card whose open criteria already live as sub-issues is an
  investigation-only iteration.** Record the split in its comments, reset its
  Status to the phase its ledger supports, then pull the children — opening
  work on the parent duplicates planned units and strands the children.
- **A blocked card is parked, never skipped silently.** Skipping loses the
  blocker; parking records it where the next session finds it. When the board
  has no BLOCKED column, post the blocker as an issue comment with the failing
  command and its output, keep the card in its current phase, and stop — never
  mint a new option on someone else's board.
- **A mid-loop steer that changes the product is a new unit.** File it,
  develop it on a stacked branch, and keep any already-approved PR head
  pinned; appending a new feature to an approved PR silently revokes the
  approval. The status block then names the new card.
- **A stop that is really a question wastes the round trip.** Ask once,
  with the evidence and the card it holds, then wait. Do not re-ask, and
  do not keep working past an unanswered question that gates the next card.
- **One status block per iteration, not per phase** — mid-loop chatter is
  noise; the block closes the iteration.
- **A card the read shows `Done`/closed is not in flight — report the
  retraction and treat the invocation as a fresh pull.** The session's own
  last report names the card as open; a sibling session or a sweep under
  the shared login can merge its PR and close it between turns, so the
  carried state is a claim the board read just falsified. State the
  retraction by name in the status block (`#N read Done; PR merged by
  <actor> at <time>`), attribute the merge to its actor, and only then
  pull — continuing a closed card, or stalling on it, both lose the
  iteration. Read the issue's `state` and the PR's `mergedAt`, never the
  card's column alone: a merged PR whose card never moved is the
  stale-card case, not an in-flight one.
- **An open PR whose diff contradicts the decision the ledger settled is a
  design stop, not a dev iteration.** Park the card, post the contradiction
  with both numbers on the issue, and put rewrite-in-place vs replace to
  the operator — never reconcile it by silently pushing over a PR head you
  did not cut in this session.
- **A next-pull proposal is a claim about a card, so it takes a ledger
  read.** Before naming the next card in a status block, read that card's
  own comments and `blockedBy`: a prior investigation recorded there makes
  the "actionable, unblocked" proposal false on arrival. "To do" is a
  column, not a readiness verdict. Read the ledger of EVERY candidate in
  the column you pull from in one batch and deselect out loud. **A merged
  PR or a closed issue under an active card is stale board state: run the
  verification pass — live probes against the remaining ledger boxes, post
  the discharge evidence, tick the boxes, flip it to Done — then pull.**
- **A board whose every open active card sits behind an unanswered gate is
  a suspend, not an empty board.** Report it as suspended with the gates
  named one per line — do not re-ask a gate, do not develop on an assumed
  default.
- **A column move is not an answer to a gate you posted.** When your own
  earlier comment gated development on an operator decision, re-read the
  thread before pulling: the card sitting in the active column proves only
  that someone moved it. No reply to the named question means the gate
  stands.
- **A ledger comment is the loop's write when no card can move.** When the
  only action a card permits is recording a requalification, write it to
  the issue and read it back by id — a finding left in the conversation
  dies with the session. **An iteration closes on the ledger read, not on
  the artifact** — a card is not advanced because a PR was opened. Never
  tick a box the artifact merely makes tickable: a criterion that needs
  Flux to apply the merge is ticked from the live read AFTER the
  reconcile, with a control beside it (the same column read unfiltered
  must still list objects, or the empty result is void). Close the issue
  only when every box is forced by live state; tick the body, read the
  body back from GitHub, then close. **A criterion that names a field the
  live object does not have is not tickable — leave it open and record
  why.** An acceptance line written as `conditions[Ready].status == True`
  against an object whose condition set is `JobCreated`/`Failed` prints
  empty, not `True`; ticking it claims a string that is not there. When
  every other box is forced and the criterion is satisfied in substance,
  close on the decision's own branch with the unticked box and the real
  condition set named on the ledger, and tell the operator the criterion
  needs rewriting — never rewrite an acceptance criterion yourself.
- **A write that went out without a go-ahead is reported before anything
  else.** Stop, do not undo it on your own, re-read the remote to state
  exactly what changed, record it, and put keep-or-revert to the user.
- **A `BEHIND` PR whose CI fails only on the merge takes a merge commit,
  not a rebase.** Reproduce locally with `jj new <branch-tip> <main-tip>`
  (both parents positional) and run the suite on that tree; then fix as a
  child of the branch tip and push fast-forward.
- **`jj new --no-edit` leaves `@` on the parent.** After any `--no-edit`,
  read `@` before reading a file, and `jj edit <child>` before patching.
  Never wrap jj in `cmd || true` — it hides the exit code and turns a
  refused push into a silent one.
- **After `jj commit` + a trailing `jj new`, the landed change is `@-`, not
  `@`.** A bookmark set to `@` pins the empty child, so `jj git push -b
  <name>` ships the main tip and `gh pr create` refuses with "No commits
  between main and <branch>". Set the bookmark to the change's commit id
  (or `-r @-` when a fresh empty `@` follows it) and re-read `jj log -r
  <bookmark>` before pushing.
- **A new branch off main needs three proofs before the first edit.** `git
  fetch` updates git refs, not jj's view — run `jj git fetch --remote
  origin --branch main` and use `main`. `jj new <rev>` creates a CHILD of
  `<rev>`. Then assert the placement from the revset: `jj log -r '@-'`
  must print the main tip (compare on one fixed prefix width), and
  `@ & ::<other-open-branch-tip>` must be empty. Create the bookmark only
  after both pass.
  - **Never trust a scratch checkout by directory name.** A dir named
    `<repo>` may be a worktree whose `origin` is another repo, a different
    branch, or a stale tip: verify `git remote -v` points at the expected
    repo before any fetch or local check in it. When reusing a checkout
    for a PR head: `git fetch origin pull/<N>/head` then checkout
    `FETCH_HEAD^{commit}`. A mislabeled dir burns the fetch plus every
    `rev-parse` that follows — a fresh `git clone --depth 1` is one call.
- **Never `|| true` a write command.** A masked `gh pr comment` that was
  meant as a probe posted a real comment; the exit it hid was the one that
  would have stopped it. Mask only reads; a write runs bare and its output
  is read.
- **`gh pr list --json body` hangs on a large repo.** Body text in a list
  query is the slow path and took a tool call past its ceiling; list with
  `number,headRefName,isDraft,updatedAt` and read the one body you need by
  `gh api repos/<o>/<r>/pulls/<N>`.
- **`gh pr view --json` has no `merged` field** — it is `mergedAt` (and
  REST `pulls/<N>` has `merged`); the field list is in the error, read it
  once.
- **A go-ahead on a gate binds to the option you recommended, not to the
  cheapest one.** When the gate named options with a recommendation and
  the user says `go`, execute the recommended path whole (every part of
  it) and state which option you took in the status block; a bare `go` on
  an unstated default is a write the user has not chosen. When the gates
  were presented as one batch choice table (numbered rows, each with a
  recommendation), a bare approval ratifies EVERY row: post every verdict
  comment, run every approved live op, apply every admin batch —
  re-reading each ledger for a mid-table change before its write, but
  never re-asking per row.
- **A CI wait loop's own regex is not a verdict — the state string is.**
  Counting `pass` lines as "pending" prints `PENDING=9` beside a green
  run; read `mergeStateStatus` and the per-check states, and treat a loop
  counter as a hint only.
- **Project numbers collide across orgs.** Two orgs can both have a
  project number 4 that are entirely different boards, and the pull script
  prints a plausible `cards: N / total M` for either. Before trusting a
  pull, verify the board's `projectV2 id` + title against the board the
  session recorded — the first cards of the output already give it away
  (every card in one unrelated repo is a different board, not an empty
  one).

## Verification

```bash
# per iteration: the card moved and the evidence exists
gh issue view <N> -R <org>/<repo> --json state,comments -q '.state'
gh pr view <PR> -R <org>/<repo> --json state,url -q '"\(.state) \(.url)"'
```

Done when: every pulled card is landed, parked BLOCKED with rationale,
carried as a stacked unit, refused by the admission gate with the card left
in place, or the budget expired with the standing report stating which.
For cards worked from the kanban board, `kanban_show` each one
and verify its completion metadata against the real artifacts before
`kanban_complete` — a child self-report is not proof.

## See also

- `sks-project` — the board this loop reads.
- `sks-plan` — the strategy plane upstream of this loop; an empty board
  with an unconverged backlog routes back there.
- `sks-dev` — the unit lifecycle each card runs, and the owner of the
  stacked-branch rule.
- `sks-land` — landing a stack, top link first.
- `sks-delegate` / `sks-async` — the ladder rungs.
- `sks-investigate` — defect routing before the ladder.
- `sks-milestone` / `sks-release` — milestone close and the release cut at
  milestone end.
- Harness kanban primitives — the durable multi-agent queue the loop pulls
  from (`kanban_list` / `kanban_complete` / `kanban_schedule`); the board
  survives restarts, in-process delegation does not.

## Cleanup

Resources one loop iteration creates, and their removal.

### Unit workspaces

Units run through `sks-delegate` or `sks-async` workspaces.
When a unit lands or is abandoned, remove its workspace per
that skill's cleanup (`jj workspace forget` plus `rm -rf` of
the directory). A leftover workspace from a finished unit is
garbage, whatever its name suggests.

### Scratch files and checkouts

Probe scripts and scratch checkouts live in the session scratch
dir. Remove the ones this iteration created once their verdict
is recorded. Never trust a scratch checkout by directory name
when deciding it is yours to delete — confirm from content.
Commits the loop created are deliverables, not cleanup: they
leave through the normal landing path or not at all.

## Execution ledger

Track the work in the harness todo toolset (`todo_list`): one entry per
work item (gate, review round, investigation phase, issue, or hypothesis
check; one plain entry for a single short action), marked complete only
when the item's gate has passed and the read-back confirms it, and marked
skipped with a reason when the item does not apply — the todo list is the
execution record; status prose only reports outcomes.
