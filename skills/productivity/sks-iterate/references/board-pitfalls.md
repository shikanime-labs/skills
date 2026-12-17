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
- **A card assigned to ANOTHER profile is advanced, never completed.**
  `kanban_list <status> --assignee <profile>` and the card detail name its
  owner; `kanban_complete` there dispatches its children onto that owner
  and into whatever quota wall it sits behind. Do the part that is yours —
  discharge the ledger boxes the issue still holds open, tick them from
  live reads — then hand the rest forward as ONE comment on the card naming
  what is discharged, what remains, and the evidence links, and leave the
  card in its column for the owner.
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
- **Org-owned Projects V2 boards are cross-repo.** A read selects
  `repository { nameWithOwner }` inside each `Issue` and `PullRequest`
  fragment, or it collides issue numbers with other repos: `#12` is one
  card per repo on the board, never one card. `DraftIssue` carries no
  `repository` field, and selecting it in that fragment fails the whole
  query — read draft issues by item id.
- **A board read pages `items` until `hasNextPage` reads false.** An
  audit that stopped at 100 items called targets missing that sat on
  later pages.
- **`Milestone` has no `startDate`, and `Issue` has no `startDate` or
  target date.** Both dates are org issue fields: read them there, never
  off the milestone object.
- **A dispatcher status notification is a claim about the past, not the
  board's present.** On any `completed`/`crashed`/`timed_out`/`blocked`
  notification, read the card's `task_events` tail and its heartbeat age
  before acting. A `timed_out` or `crashed` landing minutes after
  `completed` is the worker session exhausting its iteration budget after
  it finished: the card status does not revert, the dispatcher retry is
  usually already claimed, and the correct action is none. A repeat notice
  for a card already dispositioned is an echo: one re-read to confirm the
  state matches the known disposition, then nothing. A `timed_out`
  arriving with no prior `completed` event can still be "none": read the
  card's comments before waiting on the retry — a worker that finished
  the work and died on its iteration budget before its own
  `kanban_complete` leaves the completion record in the comments; the
  operator session spot-checks the claims against live state (removed
  paths absent, backups valid archives, kept items untouched) and runs
  `kanban_complete` itself, instead of letting the retry redo finished
  and potentially destructive work.
- **Never block or park a card whose heartbeat is fresh.** `kanban_block`
  on a live card reaps the in-flight run mid-write and the work is lost.
  Read `heartbeat_age_s` first; let a live run land, then park.
- **A cancelled card needs a cancel briefing in its own comments, not a
  promise to police it later.** A creation that raced a scope steer
  auto-promotes and dispatches the moment its parent completes — the
  planning session may be compacted or gone by then. Before the parent
  completes, post the full briefing on the child: CANCEL with the reason,
  the allowed action if dispatched anyway (make no writes, post one
  comment citing the cancellation, self-block `needs_input`), and the
  operator decision it waits on. A worker that reads this no-ops cleanly
  even when no one is watching.
- **`kanban_block` is claim-aware, not status-aware in your favor.** It
  only lands on a card the dispatcher is not holding — a `running` or
  freshly claimed card rejects it ("unknown id or not in running/ready"),
  and a parent-gated child still in `todo` rejects it too. Park a gated
  child by neutralizing its dispatch instead: cancel briefing on the
  child plus relay guidance on the parent, or `kanban_schedule` the child
  far out. Re-read status after any rejection — the card may have been
  claimed between the read and the write.
- **A steer arriving after a card is `done` gets a NEW card** naming the
  artifact to amend — branch, head sha, workspace path, the exact edits
  and what to leave alone. Never re-run a finished card, and never let
  the follow-up open a second PR for the same unit.
- **A steer that changes the shape of a running dispatcher card is
  written to the card body, not only to a comment.** A dispatcher-owned
  card is not in this session's spawn tree, so `delegate_task steer`
  cannot reach it, and a comment does not change what the completion is
  judged against. Rewrite the body as a self-contained spec (the board's
  edit command, `hermes kanban --board <b> edit <id> --body`, then read the
  body back) and post the same text as a comment for the run log. A run
  already past its steer keeps working the old shape until its budget
  runs out — the redirect lands on the retry, so let it; never drive the
  same unit from the orchestrator while the card can still be claimed.
- **Leave `completion_contract` local-only on cards whose repo has no
  required checks.** A repo or PR-url contract there is unsatisfiable
  and the worker blocks at completion; no CLI flag changes it. Repair is
  one guarded write on the board's `kanban.db` (`UPDATE tasks SET
  completion_contract='local-only' WHERE id='<card>'`), then read the
  contract back on every card.
- **A worker's "landed" covers the source, not the consumer.** A merged
  catalog or deploy PR says nothing about the live profile, checkout or
  cluster that consumes it; `hermes skills update` skips `local`-source
  installs. Before accepting the completion, grep the new string in the
  installed body on every profile (`hermes skills list`, `hermes -p <p>
  skills list`) or read the live object, and finish the rollout yourself
  when it is missing.
- **A creation that raced its own scope steer is a duplicate lead, not an
  approved unit.** A worker that files the issue or card minutes before
  reading the steer acted on a decision not yet made: the artifact stays
  only if the steer's own terms allow it, and the work is routed to the
  operator for a disposition decision — never executed on the strength of
  the card alone.
- **Post the gate state on children BEFORE completing a gated
  parent.** Children auto-promote and get claimed within seconds of the
  parent's `kanban_complete` — a worker dispatched onto a parent whose
  artifact is still draft or unmerged behind an operator gate burns its
  run discovering the deployment never happened. Push a card comment
  (gate open, what to check, expected parked outcome) before the
  completion write, not after.
- **On claiming a child, verify the parent's artifact is deployed before
  running.** Parent-done is not artifact-live: read the parent's
  completion metadata and the chain's issue state (PR merged? Flux
  applied? replicas serving?). When an operator gate holds the artifact,
  precondition-check and park `needs_input` instead of validating an
  undeployed config, and capture any baseline the real run will need
  while parked: pre-run every rootless step (builds, evals, command-form
  proofs), snapshot the files the gated action overwrites without backup
  (activation-style installs), attach a runbook whose Step 1 is the one
  gated command plus a fallback path, and block with the one-line ask
  and any design confirmation the outcome depends on — the operator's
  action becomes one paste and the retry starts from evidence.
- **Recording an operator decision is one comment plus the affected box
  lines.** When the user settles a design choice after the ledger was
  written, post ONE decision comment on the issue and reword only the
  lines the choice makes false — open and closed alike: a ticked box
  describing the superseded shape is a false claim, so reword it and leave
  it ticked. Criteria the decision adds are proposed to the operator, not
  authored. Do not widen into other boxes, and never tick a box on the
  strength of a decision — ticks come from live reads.
- **ProjectV2 field writes have per-argument GraphQL types.**
  `updateProjectV2ItemFieldValue` takes `singleSelectOptionId` as
  `String!` — declaring the variable `ID!` fails `Type mismatch on
  variable $o and argument singleSelectOptionId (ID! / String)` and no
  write applies. Read option ids live from the field
  (`node(id:<fieldId>){... on ProjectV2SingleSelectField{options{id name}}}`),
  then read the option NAME back after the write — never the exit code.
