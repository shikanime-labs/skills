# Board pitfalls

Read `references/board-pitfalls.md` when a pull, gate, ledger
write, or board read misbehaves mid-loop.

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
  the column you pull from in one batch and deselect out loud. A merged
  PR or a closed issue under an active card is the stale board state
  case: run the verification pass in step 1 (Pull), then pull.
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
- **Never trust a scratch checkout by directory name.** A dir named
  `<repo>` may be a worktree whose `origin` is another repo, a different
  branch, or a stale tip: verify `git remote -v` points at the expected
  repo before any fetch or local check in it. When reusing a checkout
  for a PR head: `git fetch origin pull/<N>/head` then checkout
  `FETCH_HEAD^{commit}`. A mislabeled dir burns the fetch plus every
  `rev-parse` that follows — a fresh `git clone --depth 1` is one call.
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
- **A jj or `gh` command that misbehaves mid-loop has a recorded
  rule.** Read `references/toolchain-pitfalls.md` before improvising
  around it.
- **Project numbers collide across orgs.** Two orgs can both have a
  project number 4 that are entirely different boards, and the pull script
  prints a plausible `cards: N / total M` for either. Before trusting a
  pull, verify the board's `projectV2 id` + title against the board the
  session recorded — the first cards of the output already give it away
  (every card in one unrelated repo is a different board, not an empty
  one).
