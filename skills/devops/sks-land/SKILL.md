---
name: sks-land
description:
  Use when landing a target-org PR after reconciliation by sks-converge and
  review approval gates pass; closes the linked issue deliberately.
version: 0.9.1
author: Automata
license: Apache-2.0
metadata:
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
      - sks-context
      - sks-project
platforms:
  - linux
  - macos
  - windows
---

# PR Landing

Land an org PR only after `sks-converge` **reconciled** it and a human
approving review is in place — protect `main`. Scope:
`references/shikanime.md`. Not for opening, `sks-pr`; review, `sks-review`;
the draft→ready flip, `sks-pr-ready`; reconciling, `sks-converge`;
or direct "push to main".
This skill only lands.

## Plan lookup

Before working an item, read the `sks-plan` that produced it and use its unit
table and dates. The plan owns Start date and Target date; never replace them
with a guess. If no plan exists, say so and route the item back to
`sks-plan` — but only for board-driven units: a standalone bump with no
linked issue and no card is not a plan unit; record "no plan" and
proceed, and the plan/date-slip steps below become recorded no-ops.

The board is the plan's state: a unit's card carries its lifecycle and its
dates. Landing a unit is therefore a plan update — flip the card (step 4
below) and record any slip against the planned Target date; never leave a
landed unit reading `In progress` or `In review`.

## When to Use

- "Land an org PR after DoD gates pass."
- "Close an issue deliberately after merge and verify N-of-N."
- "Run post-merge sync for docs and downstream rebases."
- "The webhook fires on a PR that is already MERGED — run the
  retroactive audit instead of a merge."

## Pre-landing gates

Five gates, each with its check command and BLOCKED verdict: triaged
issue and PR, DoD discharged from the live ledger, mandatory-approver
approval on the current head, non-bypassable, conversations
reconciled, commit/PR conventions verified — never eyeballed. The
checks live in `references/landing-gates.md`; read it before every
landing and re-verify on the current head.

Re-verify every gate on the merge instruction itself, even when the PR
read ready an hour earlier — CodeRabbit and human reviewers file threads
asynchronously, and a `COMMENTED` review with unresolved inline threads
blocks `required_review_thread_resolution` exactly like a
`CHANGES_REQUESTED` one. A thread that lands AFTER the PR was triaged is
the normal case, not an anomaly: on `land`, read
`.../pulls/<M>/reviews` and `reviewThreads` first; new unresolved threads
→ `sks-converge/references/pr-resolve.md` Gate 4, fix, re-push, re-run
CI, THEN approve and
merge. Never merge on a green that names a head older than the live one.

Gate amendments: Gate 1 is a write — but a repo whose own merged
history is bare of PR metadata is vacuous, and a bare PR on a triaged
repo gets the ISSUE's metadata mirrored onto it. Gate 2's ledger is
the ISSUE body; boxes decidable only after the deploy are post-merge
by construction — land unchecked, write the scoping down as an issue
comment BEFORE the merge: it names each box, why it is undecidable
pre-merge, and that it discharges from deployed-host evidence. An
unscoped unchecked ledger reads as an unmet gate to the next reader,
and a sibling automation may close the issue on the merge notification.
Gate 3: `gh auth status` before any identity switch; a
`maintain`-only bot has no `--admin` path. Gate 4: repo-wide removal
claims are not evidence — grep the FULL tree at the head SHA and
bounce. Shapes: `references/merge-gates.md`,
`references/ledger-and-board.md`.

Track the landing in the execution ledger: one entry per landing gate, marked
complete only when the gate's check has passed on the current head and been read
back, and marked skipped with a reason when the gate does not apply — the ledger
is the execution record; status prose only reports outcomes. When running under
the Hermes harness, read `sks-context` for the ledger toolset.

## Merge

A lone PR lands through `scripts/land.py` in this skill's directory: `check`
reads the gates against the signed head, `land` squash-merges pinned to it
and proves the landed tree, `cleanup` deletes the branch once merged, each
in its own call without a wait. The calls and what each one proves are in
`references/landing-gates.md`. The `gh pr merge` commands in this section
are the fallback.

A base that requires a merge queue takes none of them: `scripts/land.py
land`, `gh pr merge --admin` and the sha-guarded PUT are refused, because
the queue is the only lane onto `main`. Run gates 1–5 unchanged, then arm
auto-merge bound to the head, wait for the queue's `merge_group` build, and
read the landed sha once the PR reports merged. A red `merge_group` run is
an ejection to triage, not a failed merge. The shikanime-labs queue repos
and the call: `references/shikanime.md`.

A PR can already sit IN the queue when the landing starts — the operator
armed it, or a sibling session did. Before pushing or re-arming, read the
timeline events and the queue entry live: the protected branch refuses
updates while queued, the arm and the approval may already be actioned,
and only issue/board/PR-side fixes stay open mid-queue. The scenario
playbook: `references/shikanime.md` → "Operating a PR already sitting in
the queue".

`gh pr merge --squash [--admin]` for a lone PR, base `main` — watch and
merge are two separate steps, never one chain. When `gh pr merge` refuses
with `the base branch policy prohibits the merge` (or REST `PUT
pulls/<N>/merge` answers a bare `404`) on a PR whose gates all read
satisfied, that is the client pre-check, not GitHub: retry once with
`--auto --squash` — it lands immediately when nothing is actually pending —
see `references/landing-gates.md` and the Pitfalls. For a stacked PR, run the
gates for every PR being landed, then land the TOP-most unmerged PR with
`gh stack merge <top-pr> --yes --squash`; it waterfalls that PR and every
parent below in one action. Where the `gh stack` extension is absent
— which is the org rule — land the parent first as a lone PR, then re-verify the
child; hidden native stacks behind `baseRefName: main`:
`references/merge-gates.md`.
Before that merge, and again after any link lands, recheck every remaining
link's live state via
`gh pr view <n> -R <org>/<repo> --json mergeable,mergeStateStatus`.
A `CONFLICTING` / `DIRTY` link is `BLOCKED`: rebase onto the new base
(`sks-converge` Procedure 0; if the base was deleted, retarget to `main`
first), re-push, re-approve on the new head, re-run CI, and recheck until
`MERGEABLE` / `CLEAN`.
Never merge links base first. The procedure lives in
`references/landing-gates.md`.

A draft PR refuses even an admin merge: `gh pr ready <M>` first, then
re-read `headRefOid` and fire the head-bound merge; a `skipping` check
row satisfies CI-green — only `pending` or failed rows block.

Rulesets can veto `--admin`: a code-owner ruleset with empty
`bypass_actors` rejects it, and `current_user_can_bypass: never` is
definitive — but pending required checks also read `BLOCKED` and
self-clear when CI turns green. A sha-guarded `PUT /pulls/<M>/merge`
is the cheapest oracle: its 405 body names the missing gate, and a
probe that SUCCEEDS IS the merge. Walls, last-push mechanics, and
`gh api`/GraphQL traps: `references/merge-gates.md`. The head commit's
trailers die with the squash unless `-b` carries them. A stale or wrong
message on one commit of a multi-commit head is not a reason to rewrite
the branch: read the repo's merge settings first —
`gh api repos/<o>/<r> --jq
'{squash_merge_commit_title,squash_merge_commit_message}'` — and where
the default is `COMMIT_MESSAGES`, pass `commit_title` and `commit_message`
explicitly on the REST merge. That lands the message you want without a
fold; a force-push over a head the operator is reviewing is never the
lazy option. A merge-queue lane takes no merge-time message: the
generated squash keeps `Signed-off-by` but regenerates `Co-authored-by`
from commit authorship, so read the trailers back by name from the
landed commit per `references/shikanime.md`.

CI red at merge time: reproduce the failing check on `main` first —
if main fails identically the red is repo-level; never self-authorize
a merge on red, see `references/red-ci-triage.md`. When retries AND the
DoH proxy both fail, the merge is still one sha-guarded REST PUT —
see `references/raw-api-merge.md`.

### Armed head-bound auto-merge, a bounded exception

Watch-and-merge chains stay forbidden. When the operator has authorized
landing and only one gate remains, that gate's arrival may be ARMED: a
bounded watcher firing a merge bound to the frozen head SHA via
`--match-head-commit` — a new push can never enter that merge, which
is what makes arming safe. Missing any precondition, keep watch and
merge separate. Watcher scripting and rate limits:
`references/runtime-notes.md`.

## Dropping a PR on operator direction

An explicit "drop <PR>" is operator consent to abandon, not to merge — the
landing gates do not run. Read the linked issue's LIVE close state FIRST
(`gh issue view <N> --json state,stateReason,closedByPullRequestsReferences`
plus its last comments): a `NOT_PLANNED` operator close that names a
superseding PR or a parked fix is the recorded direction — cite it in the
close comment, never reopen it, and never close an open linked issue on
your own word. Then `gh pr close <M>` with a trail comment naming why,
tear down the head branch with the same probe-then-delete as post-merge
step 7 — a close deletes the remote branch only in some configurations —
and read the close back (`--json state,closedAt`) before reporting. A
dropped PR closes nothing: the linked issue keeps whatever state the
operator gave it.

## Reopening a closed PR

An explicit "reopen and merge" is the per-PR landing consent; it covers
the named PR only — not its siblings, pair, or stack. Restore the branch
at the exact closed sha from `refs/pull/<N>/head` (fetch the object before
pushing — see the landing-gates pitfall), `gh pr reopen <N>`, re-run every
pre-landing gate on the restored head, then merge pinned to it with
`--match-head-commit`. A PR body that names a paired PR ("these land
together") keeps its order: land the named one, flag the pair as a
follow-up, never merge the unnamed one on the same word.

## Post-merge

Issue requalification after merge (ledger advance, deliberate close, board
card) is owned here — do not duplicate it as a separate webhook/automation
route.

1. Verify: `gh pr view <M> --repo <org>/<repo> --json state`.

2. Run the acceptance gate, the deployment gate. A merged PR is a
claim, not a
   verified outcome — the gate runs, it is not assumed. Deploy first: resync
   for agent/skill repos (consumer-catalog recipe, incl. the pop-conflict
   classification, in `references/shikanime.md`), apply for infra (the
   repo's deploy step). Acceptance differs per landing type (comin,
   Flux, OCI image, tag pin, skill-catalog, docs-only, bot-config,
   darwin) — read the matching section of `references/deploy-gates.md`
   first. Then surface the deployed state and ask the user to validate
   it. Do NOT close the
   issue or report the landing complete on merge alone; only the user confirms
   the running change. If the user rejects, treat it as a reported defect: fix
   via a new PR, re-deploy, and re-request acceptance.

   For a comin-deployed change in machine-config repos the gate has a third
   outcome besides accepted / rejected: **merged, not yet applicable**. Read
   Builder and Deployer per host; when the hosts that can apply the change
   are wedged on an unrelated build fault, the merge is sound and the
   acceptance is BLOCKED — record the per-host table on the issue, cross-link
   the blocking fault, and say so; never read a green post-merge run or an
   agent-role host's Deployer as rollout. Role gating:
   `references/shikanime.md`; comin read-back: `references/deploy-gates.md`.

3. Close the issue **deliberately**: re-read the live ledger — the Gate 2
   read went stale the moment it ran —

   ```bash
   gh issue view <N> --repo <org>/<repo> --json body --jq .body
   ```

   advance met items in the issue body from verified evidence only
   via `gh issue edit <N> --repo <org>/<repo> --body-file <updated body>`,
   then close only when zero unchecked `- [ ]` items remain (impossible
   items struck with a comment per `sks-issue`, never dropped):

   ```bash
   gh issue close <N> --repo <org>/<repo> -c "Discharged by <PR URL>"
   ```

   Tick a ledger by script, not by hand-editing a fetched body: unique
   prefix per box, byte-identical untouched lines, PATCH, read back and
   compare; idempotent. Corpus-wide claims are verified
   programmatically — see `references/ledger-and-board.md`.

   A ledger that will not reach N/N is a reported defect, not a close.

   Before editing, read `state`, `closed_by` and `closed_at` on the issue:
   a sibling automation on the shared login may already have closed it on
   the merge notification with boxes unticked. That close is not a
   discharge — reopen with a comment naming the undischarged boxes, then
   proceed. Reopen bare (`gh issue reopen <N> --repo <R>`) and post the
   rationale as a separate `gh issue comment <N> --repo <R> --body-file
   <file>`: the reopen command takes no file-body flag, and an inline
   rationale mangles the backticked commands the discharge conditions cite.

4. Update the plan on the board card. Read the card's Status first — a merge
   or a sibling-automation close may have auto-moved it to `Done` while the
   issue is still open with unchecked boxes; then move it BACK to
   `In progress` and say so in the report — a `Done` card over an open,
   undischarged issue is a stale card, not a landing.

   ```bash
   gh api graphql -f query='query{ node(id:<itemId>){ ... on ProjectV2Item{
     s: fieldValueByName(name:"Status"){
       ... on ProjectV2ItemFieldSingleSelectValue{ name } } } } }'
   ```

   Re-read the Status option ids from the live board before every write
   and bind the id to the NAME — a carried id is positionless memory and
   lands the card in the wrong column. Read back the name after the
   write, never the exit code.

   Not `Done` → set it per the `sks-project` Procedure. Then reconcile
   dates against the unit table: `mergedAt` past the planned Target date is
   a slip — write the actual landing date and say so in the report, never
   move Target to match. Under the parent epic, read the sub-issue tree
   per `sks-plan` step 6: a landed unit closes its node; when every child is
   closed, surface the epic for `sks-milestone`, do not close it from here.

   A card whose linked issue stays open is HELD at `In progress`, not
   flipped — `Done` over an open issue is a false report. Probe
   membership with `--json projectItems`, never sunset `projectCards` —
   see `sks-project`.

5. Rebase downstream: if other PRs sit on top of the merged branch, rebase them
   onto the new `main` with `jj rebase -d main`.

6. Sync the wiki when the org's docs doctrine says the change has a
   wiki surface (org fact — canonical-docs home, VERIFIED-skip rule, the
   lying REST API: `references/shikanime.md` for the shikanime org,
   mechanical steps in `references/wiki-sync.md`).

7. Teardown the landing bookmark. A merge deletes the remote branch only
   in some repo configurations — never assume it, and never read a
   "Nothing changed" push as proof: `jj bookmark delete` and `jj git push`
   remove the local bookmark and its tracking ref, and say nothing about the
   remote ref. Remove the local side, then delete the remote ref if it is
   still there:

   ```bash
   jj bookmark delete <branch>
   jj git push --remote origin
   gh api repos/<org>/<repo>/branches/<branch> >/dev/null 2>&1 \
     && gh api -X DELETE repos/<org>/<repo>/git/refs/heads/<branch>
   ```

   The first call is the check: it exits 0 only while the branch exists, so
   the deletion runs exactly when it is needed. After the remote ref is
   gone, `jj bookmark list` keeps the tracking ref as `name (deleted)` —
   `jj bookmark forget <branch>` clears it. A stale merged branch feeds
   the stale-branch audit surface. Plain-git teardown and the lying
   `branches/<branch>` probe: `references/runtime-notes.md`.

8. Drop the isolated workspace if you used one. Landing is a remote
   `gh pr merge`; the local checkout that held the change is then dead weight.
   sks-land never auto-deletes a workspace — remove it deliberately:

   ```bash
   jj workspace forget <name>
   rm -rf <path>
   ```

   `forget` takes the workspace _name_ from `jj workspace list`, not the
   path — strip the trailing `:` the list prints, or the forget silently
   no-ops. After it, a `jj git fetch` abandons the local-only commit and
   leaves the bookmark `(deleted)`; `jj bookmark forget <branch>` clears
   it.

### Close the board card

When the harness carries a work board, the unit's card lands with the
PR. When running under the Hermes harness, read `sks-context`
for the card close/hold primitives. After the merge and the deliberate
issue close above, close the card with verified state — a worker
self-report is never proof — or hold it while landing is blocked
(unresolved review threads, red CI, a ruleset wall), so the board reflects
reality instead of a card stuck `running` over a merged PR. No board in
the harness → recorded no-op; the issue ledger above stays the state.

If the merge already fired — operator click, sibling lane, or a
connection-error merge that reached the server anyway — read `state`
FIRST: a MERGED read converts the run to a retroactive audit
(`references/operator-landed-audit.md`).

## Pitfalls

Landing pitfalls — stack async merges, deleted base branches, fetch
abandonment, queue enrollment hangs, stale approvals after a push, and
the approval that never clears because the approver once pushed the
branch — read the push-actor set before the committer — live in
`references/landing-gates.md`. Ruleset walls and `gh api`/GraphQL
traps: `references/merge-gates.md`. Auto-merge ruleset authoring
(required-context stability, ruleset API param traps):
`references/github-rulesets.md`. Red-CI ladder:
`references/red-ci-triage.md`. Raw-API merge fallback:
`references/raw-api-merge.md`. DNS outages on the DoH path, rate limits,
watcher scripting, clone-free reads, stale head bindings and the
close/reopen kick, branch-delete lag:
`references/runtime-notes.md`.

## Verification Checklist

- [ ] Issue tasklist N/N checked with evidence.
- [ ] Mandatory approver approval on head (non-bypassable;
      `references/shikanime.md`); `sks-review`
      approval; human review where protection requires.
- [ ] All conversations reconciled per `sks-converge`.
- [ ] PR history clean AND relevant: every commit a logical unit with an
      imperative ≤ 72-char subject, no `fixup`/`wip`/jj artifacts; restructure
      with `jj squash`/`split`/`rebase` before landing if not; the `sks-converge`
      pre-gate covers it.
- [ ] `sks-commit` + `sks-pr` conventions verified (subject imperative, PR title
      parity).
- [ ] CI green.
- [ ] Watch and merge ran as separate steps (no `watch && merge` background
      chain); gates re-verified on the head that merged.
- [ ] Merged a lone PR with `scripts/land.py land`, or via `gh pr merge
      --squash [--admin]` where the script cannot run; a stacked PR
      via `gh stack merge <top-pr> --yes --squash` — top first, all parents
      in one action, never link by link from the base; with the `gh stack`
      extension absent per the org rule, parent first as a lone PR, child
      re-verified after.
- [ ] On a merge-queue base: armed bound to the head after approval, the
      `merge_group` run green, the landed sha read after the merge.
- [ ] Issue closed deliberately with rationale.
- [ ] Landing bookmark removed locally and reconciled on origin.
- [ ] Plan updated: board card reads `Done` — read before write, the merge
      auto-moves it,
      or HELD at `In progress` while the issue stays open undischarged;
      Target-date slip recorded if `mergedAt` ran past plan; epic surfaced
      when its last child closed.
- [ ] Board card closed (metadata: PR url, commit, verification evidence)
      or held while landing is blocked — primitives in `sks-context`
      under the Hermes harness; no-op recorded when the harness has no board.
- [ ] User accepted the deployed change (manual acceptance gate, post-merge
      step 2) — merge alone is not the end state. A comin-deployed change
      blocked on a host-side fault is recorded as BLOCKED on the issue,
      never reported as deployed.
- [ ] Issue read back AFTER the post-merge writes: `state`, `closed_by`,
      `closed_at` — a close by the shared login minutes after merge is
      reopened, not accepted; board card matches the issue's real state.
- [ ] Wiki pages synced when the org's docs doctrine makes it mandatory
      per post-merge step 6.

## Verification

```bash
gh pr view "$N" --repo "$R" --json state,mergeCommit,baseRefName
gh pr checks "$N" --repo "$R"   # all green before merge; bookmark absent after
```

## Repo-specific notes

Read the merge-queue section of `references/shikanime.md` before landing
on `shikanime-labs/skills`, `machines` or `manifests`: `main` requires a
merge queue there and refuses every direct merge.

Read `references/cloud-pi-native.md` when landing in a cloud-pi-native
repo: the Gate 5 flip, the SonarQube gate, the French post-merge rationale.

## See also

- `sks-context` — environment and harness facts, tool choice; read it
  first. When running under the Hermes harness, read `sks-context`
  `references/hermes.md` for the harness primitives (execution ledger,
  board/kanban, delegation, CLI).
- `sks-investigate` — root-cause research before any fix.
- `sks-commit`, `sks-pr` — the conventions Gate 5 enforces before merge.
- `sks-pr-ready` — the draft→ready flip that precedes the human approval.
- `sks-project` — card Status flips, including the
  `gh project item-edit` CLI path and the multi-status-field flip (boards
  carrying both Status and Queue need both flipped on landing).
- `sks-tldr` — the landing report block, after user confirmation.
