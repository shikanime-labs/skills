# Operator-Landed PRs and the Retroactive Audit

When the merge already fired — operator click, sibling lane, auto-merge,
or a connection-error merge that reached the server — the landing converts
to an audit. Settle state first, audit the landed commit, then complete
the post-merge sequence.

## The operator lands it mid-verification

The head can move several times while gates are being verified (requeue
commits, operator pushes). A landing webhook can also fire on a PR the
already merged — read `gh pr view --json state` FIRST; if it says MERGED,
the run converts to a retroactive audit, not a merge attempt. An OPEN read
alone never proves the PR is unmerged: the operator can approve-and-land
it while your gate sweep runs, and cached views keep saying OPEN — when
teardown or any post-merge action is about to fire, settle the
authoritative state from the events timeline
(`gh api repos/<R>/issues/<M>/events --jq '[.[] | select(.event=="merged"
or .event=="closed") | {event, actor: .actor.login, created_at}]'`), which
also carries the attribution (who merged, when) the report needs. On a merged PR
`mergeable`/`mergeStateStatus` read `UNKNOWN` — that is the post-merge state,
not a gate failure; audit against `state`, `mergedAt`, and `mergeCommit`
instead of chasing the UNKNOWN. The same UNKNOWN also appears on an OPEN PR for
minutes after a fresh approval or push while GitHub recomputes mergeability —
re-read `state` FIRST (the merge may already have fired), and if it is genuinely
OPEN do not poll the recompute to exhaustion: ground-truth mergeability
clone-free with `gh api repos/<R>/compare/<baseRefOid>...main --jq
'[.files[].filename]'` — main's new commits not overlapping the PR's changed
files means no conflict is possible, and `--match-head-commit` pins the merge to
the verified head; if that compare's commit list already carries the PR's own
squash subject (`<title> (#N)`), the PR merged and the run is a retroactive
audit. REST reports `mergeable_state` lowercase (`unknown`) while GraphQL
reports `UNKNOWN` — a case-sensitive polling comparison silently breaks the loop
after the first try; match case-insensitively. Never enter a
mergeable/mergeStateStatus
polling loop before confirming `state` is OPEN: a merged PR answers UNKNOWN
forever and the loop burns minutes for nothing. When a combined `gh pr view`
query's output gets truncated before `state` is visible, re-read `state`
alone before concluding the PR is still open. `gh pr view --json reviews` can
render entries with `user: null`, and
`commit_id: null` even when the reviewer login is present — useless for the
head-bound approver gate; verify reviewer login + bound commit only from the
REST `repos/<org>/<repo>/pulls/<M>/reviews` endpoint. And never read a
non-null `merge_commit_sha` as merged: an OPEN pull carries the WOULD-BE
squash sha there; only `merged: true` (or a `mergedAt` timestamp) is merge
evidence.
**Sibling automation lanes can finish the whole sweep while you wait.** Land
webhooks for one PR fire per event, so several lanes run the same landing
concurrently; one can merge AND run the full post-merge sweep while another is
still at its gates or asleep on a rate-limit reset timer. Before merging after
any long wait, and before re-running any post-merge step (board flip, wiki
sync, issue close, evidence cron), settle the live state first:
`gh api repos/<R>/pulls/<M> --jq '{merged, mergedAt}'` answers instantly even
when `gh pr view` still serves OPEN, and `lcm_grep session_scope=all` on the
PR number surfaces a sibling lane's landing report. Verify each artifact the
sibling claims before doing the work yourself — issue state, `hermes cron list`
for a scheduled evidence job, the board card — because a duplicated sweep
double-posts comments, double-schedules crons, and re-closes closed issues. A
fully-covered sibling report converts your run to a verification pass, not a
redo.

A clean exit is not merge evidence either: on a ruleset-walled repo the
veto can stay silent on the firing call (exit 0, output just
`(mergePullRequest)`) and surface only on the NEXT attempt as
"Repository rule violations found: Waiting on code owner review" —
poll `gh pr view --json state,mergedAt` to MERGED before any retry,
teardown, or landing claim, and re-run the same command once to make a
silent rejection speak before concluding anything about gates.

A `gh pr merge` that dies with a connection error is NOT proof the merge did
not fire — the request can reach the server and only the response read fails.
Before any retry, poll `gh pr view --json state,mergedAt,mergedBy`; if it says
MERGED, the merge landed through some path (yours or the operator's), your
`-t`/`-b` never applied — the landed subject/body prove it — and re-firing is
impossible anyway, so run the retroactive audit on the landed commit.

`gh pr merge` answering `Merge already in progress (mergePullRequest)` means a
merge is ALREADY running server-side — do not re-fire it and do not read the
error as a blocked gate. Poll `gh pr view --json state,mergedAt` until it
flips (the state can lag OPEN for tens of seconds after the reply); a later
retry then just says "already merged". Your `-t`/`-b` never applied on this
path either — run the same retroactive audit as the already-merged case.
`gh pr merge` returns "already merged", the job is not done either way:
read the merge commit actually on `main` and verify it carries the `(#N)`
back-reference and the required trailers — any merge that fires before your
own `gh pr merge` call (UI click, auto-merge triggered by the approval
landing, or an in-progress race) uses GitHub's default squash body and
silently discards your `-t`/`-b` — a self-fired REST PUT merge can do the
same (`commit_title` applies while `commit_message` is silently ignored), so
read the landed message back after ANY merge path, not just foreign ones —
and it can drop trailers that were
present in the head commit's own message (a co-author line in the branch
commit does NOT survive into the landed squash), so the landed-commit
read-back is the only trailer evidence that counts. Audit the landed BODY
shape too, not just trailers: the default squash concatenates the branch
commit messages, so jj `*` bullets and `---------` separators land verbatim
on `main` — read `gh api repos/<org>/<repo>/commits/<merge-sha>
-q .commit.message` and flag artifact-leaked bodies as a follow-up defect
alongside any missing trailer (already on `main`; nothing to rewrite). A
subject line that appears TWICE in the landed body (GitHub's default squash
prepends the bare PR title above a branch commit that already carries the
`(#N)` suffix) is a benign cosmetic duplicate — note it in the report, do
not file it as a defect; only jj artifacts and missing/rewritten trailers
are defects. Match trailer IDENTITY (name + email), not
mere presence: a UI merge can rewrite the co-author trailer to the merger's
own identity, which passes a presence check yet still violates the org's
required-trailer rule. Attribute a trailer defect before reporting it: diff the
landed message against the head commit's own message (`gh api
repos/<org>/<repo>/commits/<head-sha> -q .commit.message`) — a required trailer
present in the head was dropped by the squash (merge-path defect), one absent in
the head was never authored (authoring-convention defect, fix belongs upstream
of the merge). GitHub can also synthesize a co-author line from the branch
commits' author emails that the head message never carried, so a co-author line
in the landed body is not evidence the branch had one. Then run the remaining
gates retroactively
on the landed head — approval on head SHA, Gate 5 shape on the landed
subject, and Gate 4 threads via GraphQL
`pullRequest{reviewThreads(first:50){nodes{isResolved}}}` (the query answers
fine on a merged PR; zero unresolved is the evidence) — then complete the
teardown steps (wiki sync check,
local/remote ref removal), and check the deploy state on the new `main` —
a red deploy/release run on the merge commit means merged-but-not-shipped:
report it as a defect, never a completed landing. Audit the PR body's own
stated outcome too ("X should turn green once this lands" is an acceptance
promise): re-check the named downstream state post-merge; unmet promises are
follow-up defects to file, not a landing to redo. Report the landed SHA and
who merged it; a missing trailer is a follow-up defect, not a footnote.
`gh pr checks <M>` still resolves against the merged head after the merge —
use it for the retroactive CI evidence instead of digging up run ids.

Teardown on an operator-merged PR is usually a no-op — prove it rather
than skip it — but a UI merge made without the delete-branch checkbox leaves
the head branch alive indefinitely after the merge, so the guarded DELETE
routinely still has to fire. It is the one write this audit keeps —
verify-only withholds the merge, not the cleanup — and only while the
branch head is still the merged PR's `head.sha`: a branch that moved on
carries someone's follow-up. On a merge that completed minutes ago a 200
from the branches GET is a surviving ref, not propagation lag. `gh api
repos/<org>/<repo>/branches/<branch>` 404s when auto-delete-on-merge fired, and
grep the checkout's bookmarks/branches for
the branch name to confirm nothing local remains. For slash-containing branch
names (`chore/foo`, `feat/bar`) that probe is the lying endpoint — settle
branch absence with `git ls-remote https://github.com/<org>/<repo>.git
'refs/heads/<branch>' </dev/null` returning empty (see Branch-delete
propagation lag) instead of trusting the GET. The downstream-rebase check
is also clone-free:
`gh pr list -R <org>/<repo> --state open --json number,baseRefName -q '.[] |
select(.baseRefName=="<branch>")'` — empty output means no stacked children sit
on the merged branch and step 4
is discharged. There is no `baseRefIsDeleted` JSON field on `gh pr view` — the
invalid-field error lists the valid fields; filter open PRs' `baseRefName`
against the merged branch name instead.
`gh pr checks` can keep rendering jobs as `pending` shortly after the
merge (stale head-commit
state). When it does, the authoritative read is the merge commit's own
check-runs:
`gh api repos/<org>/<repo>/commits/<merge-sha>/check-runs --jq '.check_runs[]
| [.name, .status, .conclusion] | @tsv'` — every row `completed` with
`success`/`skipped` is the green-on-main evidence.

On squash-merge repos, Gate 5's shape check evaluates the LANDED squash
subject, not the branch commit subjects — squash discards the branch
commits, so a garbage branch subject (even a bare `.`) never reaches `main`
and is not a merge blocker; don't rewrite history to fix it, the landed
subject is what must pass. Read the landed message via
`gh api repos/<org>/<repo>/commits/<merge-sha> -q .commit.message`. The
branch-side Gate 5 script is invalid evidence on a merged PR: on a
multi-commit squash-merge branch NO branch commit subject is guaranteed to
equal the PR title — the title carries the squashed intent, so neither
`.commits[0]` nor `.commits[-1]` may match it — and a title-parity `BLOCKED`
from the branch script is a false positive, never a defect to report; the
landed subject is the only Gate 5 evidence that counts. A default-squash
merge can also land a subject whose WORDING differs from the PR title
(GitHub uses the head branch commit's subject plus the `(#N)` suffix) —
judge the landed subject on shape alone; a wording divergence is cosmetic,
note it in the report, never a defect or a re-land trigger.
Check the linked issue's state before touching it: if the operator already
closed it, verify the ledger against merged evidence instead of forcing a
close or reopening. An already-closed issue with unchecked `- [ ]` boxes is
still a gap: `gh issue edit` works on closed issues, so advance the ledger
body to N/N from verified evidence — the closed issue should record that the
DoD was actually discharged. Exception: when the close comment itself
documents why the remaining boxes cannot discharge yet (a leg blocked
upstream, pending a future upgrade), the ledger was discharged AT CLOSE —
Gate 2 holds, record the documented reason in the landing report, and do not
reopen, re-close, or force N/N on boxes that are impossible today. Only a
close with unticked boxes and no documented rationale is a premature close
to surface as a defect. When the unticked boxes are verifiable only after the
deploy lands (e.g. an image roll still pending), they are pending, not
impossible: do not force N/N without evidence and do not reopen — comment on
the issue with the exact post-deploy verification commands and the blocker
holding them, and surface the premature close in the landing report.
Exception to `do not reopen`: when the deploy gate proves the merged change is
actively broken in production (crash-looping rollout, broken auth chain), the
close is void — the boxes are neither pending nor impossible, the work is
defective. Reopen bare (`gh issue reopen <N>`) and post the live evidence as
a separate `gh issue comment <N> --body-file <file>` — the reopen command
takes no file-body flag, and an inline rationale risks mangling the
backticked error output it quotes (shell quoting decides — an inner
backtick survives single-quoted shells but not double-quoted ones): the
failing pod's error, the acceptance boxes the defect
blocks, and the identity blocker holding the fix.
`gh pr view` has no `linkedIssues` JSON field — the
linked issue comes from `closingIssuesReferences`, and that field is a
plain ARRAY, not a `{nodes}` connection: `--jq
'.closingIssuesReferences.nodes[]'` dies with "expected an object but got:
array" — filter the array directly. A `Related:` line in the
PR or commit body citing issues — often in an upstream org's repo — is
context, not a close target: empty `closingIssuesReferences` makes the
close step a recorded no-op, not a gap to chase.

A mid-audit discovery that main and the PR head ref return the **identical
blob** from the contents API is main having advanced past the merge — not a
swallowed `?ref=` param; read `gh pr view --json state` before chasing the
"why are both refs the same" question.

**`mergeCommit.oid` can be stale on a MERGED PR** — main can be force-moved
after the merge (e.g. the squash amended to fix a Gate 5 subject or a missing
trailer), leaving the reported merge commit unreachable from `main` while the
PR still reads MERGED. Read main's live tip (`gh api
repos/<org>/<repo>/commits/main` or `ls-remote`), run Gate 5 and the trailer
audit against THAT commit, and prove content identity by comparing the two
commits' tree shas (`gh api repos/<org>/<repo>/commits/<sha>
-q .commit.tree.sha`) — identical trees mean the rewrite changed only the
message metadata, so the landing content is intact and only the landed-commit
audit target moves. When the designated approver bot is
also the PR author it cannot approve its own PR (422 on self-approve); an
APPROVED review from the operator's own human account on the exact head SHA
satisfies Gate 3 — the operator owns the approver account. Verify
`review.commit_id == headRefOid` as usual.

## Landed-diff audit on structural PRs

When the merged PR refiles or moves entries across manifests/trees, read the
landed per-file patches
(`gh api repos/<org>/<repo>/commits/<merge-sha> --jq '.files[] | "###
\(.filename)\n\(.patch)"'`) for two CI-invisible defect classes before calling
the landing clean:

- **Dropped sibling keys.** A rename hunk that deletes a line instead of
  editing it silently drops an adjacent key (e.g. a manifest entry losing its
  `path` when only `description` was meant to change), and schema-light JSON
  manifests pass CI with the key missing. Check every removed line has a
  replacement carrying the same key set — parse the landed manifest with a
  scratch script and assert required keys per entry, don't eyeball the diff.
- **Stale duplicate doc sections.** The PR updates the one section describing
  a structure but a second section elsewhere in the repo's own docs
  (AGENTS.md, README) still describes the old one. Grep the landed tree for
  the old structure's names; a straggler section is a follow-up defect to
  file, not a footnote.

When syncing wiki/README numbers after a structural PR, recount from the live
manifest (the source of truth) — never carry the doc's old count forward.
