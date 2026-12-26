---
name: sks-land
description: >-
  Use when landing a target-org PR after reconciliation by sks-converge and
  review approval gates pass; closes the linked issue deliberately.
version: 0.11.1
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-converge
      - sks-issue
      - sks-plan
      - sks-project
      - sks-sudo
      - sks-task
  hermes:
    tags:
      - github
      - pull-requests
      - merge
    related_skills:
      - sks-converge
      - sks-pr
      - sks-pr-ready
      - sks-sudo
      - sks-issue
      - sks-review
      - sks-harness
      - sks-project
      - sks-plan
      - sks-task
platforms:
  - linux
  - macos
  - windows
---

# PR Landing

Land an org PR only after `sks-converge` **reconciled** it and a human
approving review is in place — protect `main`. Not for opening
(`sks-pr`), review (`sks-review`), the draft→ready flip (`sks-pr-ready`),
or reconciling (`sks-converge`) — this skill only lands.

## Plan lookup

Before working an item, read the `sks-plan` that produced it: the plan
owns Start and Target dates — never replace them with a guess. No plan:
say so; route board-driven units back to `sks-plan`, while a standalone
bump with no linked issue and no card records "no plan" and proceeds.
The board is the plan's state: landing flips the card (step 4) and
records any slip against the planned Target date — never leave a landed
unit reading `In progress` or `In review`.

## When to Use

- "Land an org PR after DoD gates pass."
- "Close an issue deliberately after merge and verify N-of-N."
- "Run post-merge sync for docs and downstream rebases."
- "A webhook fires on a PR that is already MERGED — run the
  retroactive audit instead of a merge."

## Pre-landing gates

Five gates with verified checks and BLOCKED verdicts — triaged issue and
PR, DoD discharged from the live ledger, mandatory-approver approval on
the current head (non-bypassable), conversations reconciled, commit/PR
conventions verified — never eyeballed. The checks live in
`references/landing-gates.md`; read it before every landing.

Re-verify every gate on the merge instruction itself — reviewers file
threads asynchronously, and a comment-only review with unresolved inline
threads blocks the thread-resolution rule exactly like a
changes-requested one. On `land`, re-read the PR's reviews and review
threads first (the reads: `references/landing-gates.md` Gates 3–4); new
unresolved threads go to `sks-converge/references/pr-resolve.md` Gate 4
— fix, re-push, re-run CI, THEN approve and merge, never on a green that
names a head older than the live one.

That green is a rollup over every check-run on the head — none queued or
running, none failed — never a name-filtered subset: the jobs that decide
it carry generated names (`nix / Checks (<arch>)`), and a filter built
from job words can match only the wrapper while those are red.

Treat a bot thread that names a command or tool behavior as a probeable
claim, not noise: run its probe locally before addressing or discarding
it: tool precedence and flags shift across versions, so even a distilled
session rule can be falsified. The probe result edits the doctrine; no
defense goes into the reply.

Gate amendments: Gate 1 is a write — but a repo whose merged history is
bare of PR metadata is vacuous, and a bare PR on a triaged
repo gets the ISSUE's metadata mirrored onto it. Gate 2's ledger is
the ISSUE body; boxes decidable only after the deploy are post-merge
by construction — land unchecked, write the scoping down as an issue
comment BEFORE the merge: it names each box, why it is undecidable
pre-merge, and that it discharges from deployed-host evidence. An
unscoped unchecked ledger reads as an unmet gate, and a sibling
automation may close the issue on the merge notification.

A box phrased "green in CI on the branch head" can be structurally
undecidable when the repo skips that CI path on PR heads (a Packages
leg whose setup job skips when no derivation changed): prove what CI
ran on the head (the run read: `references/landing-gates.md` Gate 2),
and check store realizability (`nix path-info`, the ghcr tags list)
before claiming "built" — eval and flake-check are not builds. Scope
such a box to the queue group or post-merge Release build in the
scoping comment instead of checking it.

Gate 3: check the active account before any identity switch, which
`sks-sudo` owns; a bot
holding maintain-only permission has no admin path (the account check
and the bypass probe: `references/merge-gates.md`). Pushing after the
approval lands voids it — batch every pending follow-up into ONE push
before requesting review. Gate 4: repo-wide removal claims are not
evidence — grep the FULL tree at the head SHA and bounce. Shapes:
`references/merge-gates.md`, `references/ledger-and-board.md`.

Track the landing in the execution ledger: one entry per landing gate, marked
complete only when the gate's check has passed on the current head and been read
back, and marked skipped with a reason when the gate does not apply — the ledger
is the execution record; status prose only reports outcomes. Read `sks-task` for
the ledger toolset of the harness in use.

## Merge

A lone PR lands through `scripts/land.py` in this skill's directory: `check`
reads the gates against the signed head, `land` squash-merges pinned to it
and proves the landed tree, `cleanup` deletes the branch once merged —
each in its own call without a wait (what each proves:
`references/landing-gates.md`). Without the script, the merge commands
in `references/landing-gates.md` are the fallback.

A base that requires a merge queue takes none of them: `scripts/land.py
land`, an admin merge and the head-guarded raw merge call are refused —
the queue is the only lane onto `main`. Run gates 1–5 unchanged, then arm
auto-merge bound to the head, wait for the queue's group build, and read
the landed sha once the PR reports merged. A red group build is an
ejection to triage, not a failed merge. The shikanime-labs queue repos,
the arm and its reads: `references/shikanime.md`. Arming is accepted on a
head that is still red, so the arm proves no gate: only the queue's own
add event on the timeline is the enrollment.

A PR can already sit IN the queue when the landing starts — the operator
or a sibling session armed it. Before pushing or re-arming, read the
timeline events and the queue entry live: the protected branch refuses
updates while queued, the arm and the approval may already be actioned,
and only issue/board/PR-side fixes stay open mid-queue. Playbook:
`references/shikanime.md` → "Operating a PR already sitting in the queue".

For a lone PR on base `main`, merge with the squash command in
`references/landing-gates.md` — watch and merge are two separate steps,
never one chain. A refusal reading that the base branch policy prohibits
the merge (or a bare not-found from the REST merge call) on a PR whose
gates all read satisfied is the client pre-check, not GitHub: retry once
with the auto+squash form — it lands immediately when nothing is
actually pending. For a stacked PR, run the gates for every PR being
landed, then merge the TOP-most unmerged PR with the stack-merge
command; it waterfalls that PR and every parent below in one action.
Where the stack extension is absent — the org rule — land the parent
first as a lone PR, then re-verify the child; hidden native stacks:
`references/merge-gates.md`. Before that merge, and again after any link
lands, recheck every remaining link's live state (the read and its
verdicts: `references/landing-gates.md`). A conflicting or dirty link
is `BLOCKED`: rebase onto the new base (`sks-converge` Procedure 0;
retarget to `main` first if the base was deleted), re-push, re-approve,
re-run CI, recheck until the link is mergeable and clean. Never merge
links base first — procedure in `references/landing-gates.md`.

A draft PR refuses even an admin merge: flip it to ready first, then
re-read the head and fire the head-bound merge (the flip and the read:
`references/landing-gates.md`); a skipped row satisfies CI-green — only
pending or failed rows block.

Rulesets can veto an admin merge (an empty bypass list; a never-bypass
verdict is definitive), but pending required checks also read `BLOCKED`
and self-clear when CI turns green. A head-guarded raw merge call is a
write, not a read: a queue base refuses it without naming a gate, and
wherever it answers, a success IS the merge. It names the missing gate
only on a base with no queue, and never fire it on a PR someone else is
landing — armed, queued, or already merged — where the role is
verify-only. Walls, last-push mechanics, and the API traps:
`references/merge-gates.md`. The head commit's trailers die with the
squash unless the merge body carries them. A stale or wrong message on
one commit of a multi-commit head is not a reason to rewrite the branch:
read the repo's merge settings first — the settings read and the
explicit title-and-body merge payload live in
`references/landing-gates.md`; a force-push over a head the operator is
reviewing is never the lazy option. A merge-queue lane takes no
merge-time message: the generated squash keeps `Signed-off-by` but
regenerates `Co-authored-by`
from commit authorship, so read the trailers back by name from the
landed commit per `references/shikanime.md`.

CI red at merge time: reproduce the failing check on `main` first —
if main fails identically the red is repo-level; never self-authorize
a merge on red, see `references/red-ci-triage.md`. When retries AND the
DoH proxy both fail, the merge is still one head-guarded raw REST call —
see `references/raw-api-merge.md`.

### Armed head-bound auto-merge, a bounded exception

Watch-and-merge chains stay forbidden. With landing authorized and only
one gate remaining, its arrival may be ARMED: a bounded watcher firing a
merge bound to the frozen head SHA (the head-bound flag:
`references/landing-gates.md`) — a new push can never enter that merge.
Missing any precondition, keep watch and merge separate. Watcher
scripting and rate limits: `references/runtime-notes.md`.

## Dropping or reopening on operator direction

An explicit "drop <PR>" is operator consent to abandon, not to merge —
the landing gates do not run, and a dropped PR closes nothing: the
linked issue keeps the state the operator gave it. An explicit
"reopen and merge" is the per-PR landing consent; it covers the named
PR only — not its siblings, pair, or stack. Both carry their own gate
procedure — read `references/drop-reopen.md` before acting on either.

## Post-merge

Issue requalification after merge (ledger advance, deliberate close, board
card) is owned here — do not duplicate it as a separate automation
route.

1. Verify the PR reads merged — read its live state first (the read:
   `references/operator-landed-audit.md`).

2. Run the acceptance gate, the deployment gate. A merged PR is a
   claim, not a verified outcome — deploy first: resync
   for agent/skill repos (consumer-catalog recipe, incl. the pop-conflict
   classification, in `references/shikanime.md`), apply for infra (the
   repo's deploy step). Acceptance differs per landing type — read the
   matching section of `references/deploy-gates.md` first. Then surface
   the deployed state and ask the user to validate
   it. Do NOT close the
   issue or report the landing complete on merge alone; only the user confirms
   the running change. If the user rejects, treat it as a reported defect: fix
   via a new PR, re-deploy, and re-request acceptance.

   For a comin-deployed change in machine-config repos the gate has a third
   outcome besides accepted / rejected: **merged, not yet applicable**. Read
   Builder and Deployer per host: when the applying hosts are wedged on an
   unrelated build fault, the merge is sound and acceptance is BLOCKED —
   record the per-host table on the issue, cross-link the fault; never
   read a green post-merge run or an agent-role host's Deployer as
   rollout. Role gating: `references/shikanime.md`; comin read-back:
   `references/deploy-gates.md`.

3. Close the issue **deliberately**: re-read the live ledger — the Gate 2
   read went stale the moment it ran — then advance met items from
   verified evidence only, and close only when zero unchecked `- [ ]`
   items remain (impossible items struck with a comment per
   `sks-issue`, never dropped); the ledger read, the body edit and the
   close command live in `references/ledger-and-board.md`.

   Tick a ledger by script, not by hand-editing a fetched body: unique
   prefix per box, byte-identical untouched lines, PATCH, read back and
   compare; idempotent. Corpus-wide claims are verified
   programmatically — see `references/ledger-and-board.md`.

   A ledger that will not reach N/N is a reported defect, not a close.

   Before editing, read the issue's live state, closer and close time
   (the fields and the reopen command:
   `references/ledger-and-board.md`): a sibling automation on the
   shared login may already have closed it on the merge notification
   with boxes unticked. That close is not a discharge — Reopen bare
   and post the rationale as a separate comment naming the
   undischarged boxes: an inline rationale mangles the backticked
   commands the discharge conditions cite.

4. Update the plan on the board card. Read the card's Status first — a
   merge or a sibling-automation close may have auto-moved it to `Done`
   while the issue is still open with unchecked boxes; move it BACK to
   `In progress` and say so — a `Done` card over an open, undischarged
   issue is a stale card, not a landing. Re-read the Status option ids
   from the live board before every write, bind the id to the NAME (a
   carried id is positionless memory), and read back the name after the
   write, never the exit code.

   Not `Done` → set it per the `sks-project` Procedure. Reconcile dates
   against the unit table: a merge time past the planned Target date is
   a slip — write the actual landing date and say so, never move Target
   to match. Under the parent epic, read the sub-issue tree per
   `sks-plan` step 6: a landed unit closes its node; when every child
   is closed, surface the epic for `sks-milestone`, do not close it from
   here.

   A card whose linked issue stays open is HELD at `In progress`, not
   flipped. Probe membership on the live item list, never the sunset
   classic-projects field — the probe: `references/ledger-and-board.md`,
   `sks-project`.

5. Rebase downstream: rebase PRs on top of the merged branch onto the
   new `main` (`git rebase origin/main`).

6. Sync the wiki when the org's docs doctrine says the change has a
   wiki surface (canonical-docs home, VERIFIED-skip rule, the lying
   REST API: `references/shikanime.md`; mechanical steps:
   `references/wiki-sync.md`).

7. Teardown the landing branch: a merge deletes the remote branch only
   in some repo configurations, and a "Nothing changed" push proves
   nothing. Remove the local side, then delete the remote ref if it
   survives — the guarded probe exits 0 only while the branch exists
   (the probe and the delete: `references/runtime-notes.md`):

   ```bash
   git branch -D <branch>
   git push origin --delete <branch>
   ```

   A stale merged branch feeds the stale-branch audit surface. The
   teardown mechanics, the lying branch probe, and the worktree-removal
   mechanics of step 8: `references/runtime-notes.md`.

8. Drop the isolated worktree if you used one — landing is a remote
   merge; the local checkout that held the change is dead weight.
   sks-land never auto-deletes a worktree — remove it
   deliberately with `git worktree remove <path>`, then delete the
   branch with `git branch -D <branch>`.

### Close the board card

When the harness carries a work board (close/hold primitives:
`sks-task`), close the card with verified state after the merge and
the deliberate issue close above — a worker self-report is never proof —
or hold it while landing is blocked (unresolved review threads, red CI,
a ruleset wall), so the board reflects reality instead of a card stuck
`running` over a merged PR. No board → recorded no-op; the issue ledger
stays the state.

If the merge already fired — operator click, sibling lane, or a
connection-error merge that reached the server anyway — read the PR's
live state FIRST: a merged read converts the run to a retroactive audit
(`references/operator-landed-audit.md`).

## Pitfalls

Landing pitfalls — stack async merges, deleted base branches, fetch
abandonment, queue enrollment hangs, stale approvals after a push (read
the push-actor set before the committer) — live in
`references/landing-gates.md`. Ruleset walls and API traps:
`references/merge-gates.md`. Auto-merge ruleset authoring
(required-context stability, ruleset API param traps):
`references/github-rulesets.md`. Red-CI ladder:
`references/red-ci-triage.md`. Raw-API merge fallback:
`references/raw-api-merge.md`. DNS outages on the DoH path, rate limits,
watcher scripting, clone-free reads, stale head bindings and the
close/reopen kick, branch-delete lag:
`references/runtime-notes.md`.

## Verification Checklist

- [ ] Issue tasklist N/N checked with evidence; issue closed
      deliberately with rationale.
- [ ] Mandatory approver approval on head (non-bypassable;
      `references/shikanime.md`); `sks-review` approval; human review
      where protection requires.
- [ ] All conversations reconciled per `sks-converge`; PR history clean
      and relevant (imperative ≤ 72-char subjects, no artifacts) — the
      `sks-converge` pre-gate covers it.
- [ ] `sks-commit` + `sks-pr` conventions verified (subject imperative,
      PR title parity).
- [ ] CI green; watch and merge ran as separate steps (no `watch &&
      merge` chain); gates re-verified on the head that merged.
- [ ] Lone PR merged via `scripts/land.py land` (fallback: the squash
      merge command in `references/landing-gates.md`); stacked PRs
      top-first with the stack-merge command, all parents in one action
      — or, extension absent per the org rule, parent first as a lone
      PR, child re-verified after.
- [ ] On a merge-queue base: armed bound to the head after approval, the
      queue's group run green, the landed sha read after the merge.
- [ ] Landing branch removed locally and reconciled on origin.
- [ ] Board card closed with verified state (PR url, commit, evidence) —
      read before write, the merge auto-moves it — or HELD at `In
      progress` while the issue stays open undischarged or landing is
      blocked; Target-date slip recorded if the merge ran past plan;
      epic surfaced when its last child closed; primitives in
      `sks-task`, no-op recorded when the harness has no board.
- [ ] User accepted the deployed change (post-merge step 2) — merge
      alone is not the end state; a comin-deployed change blocked on a
      host-side fault is recorded as BLOCKED on the issue, never
      reported as deployed.
- [ ] Issue read back AFTER the post-merge writes: state, closer and
      close time — a close by the shared login minutes after merge is
      reopened, not accepted; board card matches the issue's real state.
- [ ] Wiki pages synced when the org's docs doctrine makes it mandatory
      per post-merge step 6.

## Repo-specific notes

Read the merge-queue section of `references/shikanime.md` before landing
on `shikanime-labs/skills`, `machines` or `manifests`: `main` requires a
merge queue there and refuses every direct merge.

Read `references/cloud-pi-native.md` when landing in a cloud-pi-native
repo: the Gate 5 flip, the SonarQube gate, the French post-merge rationale.

## See also

- `sks-watch` — bounded watch for landing waits; the script polls, the
  runner discharges.
- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-investigate` — root-cause research before any fix.
- `sks-commit`, `sks-pr` — the conventions Gate 5 enforces before merge.
- `sks-pr-ready` — the draft→ready flip that precedes the human approval.
- `sks-project` — card Status flips, including the multi-status-field flip.
- `sks-tldr` — the landing report block, after user confirmation.
