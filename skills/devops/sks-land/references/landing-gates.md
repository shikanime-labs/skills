# Landing Gates

The full pre-landing gate checks, the merge procedure, and the
landing pitfalls for `sks-land`. Read before every landing; the
body carries the routing and the post-merge sequence.

## Pre-landing gates (must already hold)

**Gate 1 — issue and PR triaged.** Both sides carry complete triage
metadata (`sks-triage` scope references): labels, assignee,
milestone, board card. Normally delivered by the `sks-pr-ready` train;
an untriaged side is triaged here — run the owning triage skill on
it and re-verify, never route upward from a landing.

**Gate 2 — DoD discharged.** Issue criteria (`- [ ]`, `sks-issue`) all checked;
re-read the ledger (unchecked box blocks merge):

```bash
gh issue view <N> --repo <org>/<repo> --json body --jq .body
```

A box phrased "green in CI on the branch head" whose CI path the repo
skips on PR heads: prove what CI ran on the head with
`gh run list --commit <head>` — eval and flake-check are not builds; scope
the box to the queue group or post-merge Release build in the scoping
comment instead of checking it.

**Gate 3 — mandatory approver approval (non-bypassable).** The org designates
one approver account (`references/shikanime.md`); before any other
review consideration, the merge is blocked until that account has an APPROVED
review on the current head commit — a stale approval after a new push does not
count, and `--admin` may bypass branch protection but never this gate. CI
green: `gh pr checks <M> --repo <org>/<repo>`. Verify the approval against the
head SHA (REST reviews carry `commit_id`):

```bash
R=<org>/<repo>; M=<PR>; APPROVER=<approver login>  # references/shikanime.md
HEAD=$(gh pr view "$M" -R "$R" --json headRefOid -q .headRefOid)
gh api "repos/$R/pulls/$M/reviews" --paginate \
  --jq 'map(select(.user.login == "'"$APPROVER"'" and .state == "APPROVED"
                 and .commit_id == "'"$HEAD"'")) | length > 0'
```

**Push-actor read — before the first approval attempt.** Under
`require_last_push_approval` the approver must not sit in the branch's
push-actor set (`references/shikanime.md`); the branch's workflow runs
record which account pushed:

```bash
gh api "repos/<R>/actions/runs?branch=<branch>&per_page=30" \
  --jq '[.workflow_runs[].actor.login] | unique'
```

Approver present → change the last pusher before approving.

The approval post runs under the approver account — locked identity switch
via `sks-sudo` — then re-run this gate's verification against the head SHA.
Re-run the FULL gate set after ANY prior write in the turn (a body edit,
a re-describe, a triage pass) — a gate verified before an earlier write
is not a gate verified at merge time, and the turn can end between the
approve and the merge, so the retry re-reads every gate instead of
resuming from memory.

**Signature gate comes BEFORE the approval.** Where the base branch carries
`required_signatures`, read the head's verification first — an approval
posted on an unsigned head is wasted, since the merge refuses on the
signature regardless and a re-sign rewrites the sha (voiding the approval):

```bash
gh api repos/<R>/commits/<head> \
  --jq '.commit.verification | "verified=\(.verified) reason=\(.reason)"'
```

`verified=false` is `BLOCKED: signature` — not an approval problem. `unsigned`
means sign-and-repush; `unknown_key` means the signing key is registered to
an account other than the commit author (sign with the author's registered
key — key-binding and `jj sign --ignore-immutable` mechanics in
`shikanime-fleet-landing`). Pick the key by the commit's AUTHOR EMAIL, never
by the gh account you happen to be operating as: a PR authored under the
operator email (`author.login` = `shikanime`) needs the workstation default
key (`jj sign` with no `--config`); signing it with the agent's dedicated
key — because the approval will come from the agent — reads `unknown_key`
on every commit and the ruleset's `required_signatures` refuses the merge.
Read `gh api commits/<sha> --jq '.author.login, .commit.verification'`
on BOTH units before posting any approval. No approval, `--admin`, or
bypass window clears
this gate; re-run every earlier gate on the NEW head after the re-push.

`False` → `BLOCKED: <approver> approval required` — request it
(`gh pr edit <M> -R "$R" --add-reviewer "$APPROVER"`) or obtain it verbally,
then re-verify on the new head. In addition, `sks-review`
approval applies as before: approved on current head; re-review if new
commits landed.

```bash
gh pr view <M> --repo <org>/<repo> --json reviews,headRefOid \
  --jq '.reviews | map(select(.state == "APPROVED")) | length > 0'
```

Agent review is pre-flight; **a human approving review is the gate.** Where
branch protection blocks self-approval (repos listed in
`references/shikanime.md`), a verbal `lgtm` from the operator (the human
who owns the approver account) AUTHORIZES the approval but does not
substitute for it: post an APPROVED review from the approver account pinned
to the head (REST `POST .../reviews` with `event=APPROVE` and
`commit_id=<head>` — `gh pr review --approve` exits 0 having posted nothing
when it has no TTY), read back `reviewDecision == APPROVED`, and only then
merge with `--squash --match-head-commit <head>`. Read that read-back
over GraphQL: right after the approval lands, REST `pulls/<M>` returns
`reviewDecision: null` and `mergeStateStatus: null` on every poll while the
APPROVED review is present and `mergeable: true` — those fields are simply
not populated for that caller, so a null never settles into `CLEAN` and must
not be read as a rejection either. One GraphQL query carries both the fields
the ruleset actually evaluates:

```bash
gh api graphql -f query='query{ repository(owner:"<o>",name:"<r>"){ pullRequest(number:<M>){
  mergeable mergeStateStatus reviewDecision headRefOid
  reviewThreads(first:10){ totalCount } } } }' --jq '.data.repository.pullRequest'
```

Merge only on `headRefOid` = the approved head AND `reviewDecision == APPROVED`
with a merge state GitHub itself calls mergeable: `CLEAN`, or `UNSTABLE` — the
latter means only NON-required checks are red (GitHub has already evaluated
the ruleset and found nothing required failing); confirm the reds are
pre-existing by reading the same check names on an unrelated sibling
branch head, never on the PR's own base (base commits often skip the job).
`BLOCKED` with every visible gate satisfied is the `gh` client pre-check —
see the `--auto` pitfall below. `--admin` bypasses
branch protection where the ruleset allows it; it NEVER satisfies a
code-owner review rule, which refuses with `405 Waiting on code owner
review` until the review exists — a merge refused on that line is the gate
working, not a reason to reach for a bypass.

**Gate 4 — Conversations reconciled.** Every inline thread resolved
(`sks-converge`'s output). If not run, do so now; if it already reported all
reconciled, skip. Resolve on evidence, not on the finding's badge or file: a
bot thread can read a stale snapshot — a file the head no longer carries, or
a config table from the branch's pre-rebase base — so probe the named file
in the PR head's tree against current `main` before editing; when they
disagree and current `main` is what the squash lands onto, post the probe
as a thread reply and resolve instead of changing correct files.

**Gate 5 — `sks-commit` + `sks-pr` conventions (verified, never eyeballed).**
Commit subject is plain-English imperative (no `fix:`/`feat:`/`chore:`
conventional prefix), capitalized, no trailing period. PR title equals the
commit subject unless the repo's own conventions say otherwise (template,
semantic-release / PR-title linting — the repo wins, see `sks-pr`); PR body
follows the repo's PR template when one exists (see `sks-pr`), else restates
the rationale. ALWAYS run the shape check
before merging — on every landing, not only when a violation is suspected; a
`BLOCKED` line is the gate working, not a tooling failure. When the repo's
conventions legitimately diverge the title (semantic-release, template), the
title-parity `BLOCKED` is waivable — document why in the landing notes. A
doc-repo commit
may carry a `doc:` prefix — that is the `sks-commit` override for doc repos,
and the check accepts it.

The check reads `.commits[0]` only, so a **multi-unit squash** (one PR,
several logical commits, PR title naming the whole change) always prints
`BLOCKED: PR title differs from commit subject` — a false positive, not a
defect. Confirm the waivable case with two reads, then proceed: every
commit subject passes the imperative/no-prefix shape on its own, and the
merge passes `-t "<PR title> (#N)"` so the landed subject is the PR title
(GitHub's default squash subject is the same line). Never rename a unit's
subject to match the PR title to silence the check — the units keep their
own subjects.

```bash
R=<org>/<repo>; M=<PR>
gh pr view "$M" -R "$R" --json commits,title,body -q '
  .commits[0].messageHeadline as $s
  # The commits payload truncates messageHeadline (~70 chars + "…") for long
  # subjects; accept a truncated headline when it prefixes the PR title.
  | ($s == .title
     or (($s | endswith("…"))
         and (.title | startswith(($s | sub(" ?…$"; "")))))) as $parity
  | if ($s | test("^(fix|feat|chore|docs|refactor|test|build|ci|perf|"
                  + "renovate)(\\([^)]*\\))?!?: "))
    then error("BLOCKED: conventional prefix: " + $s)
    elif ($s | test("^[a-z]") and ($s | startswith("doc: ") | not))
    then error("BLOCKED: lowercase subject: " + $s)
    elif ($s | endswith(".")) then error("BLOCKED: trailing period: " + $s)
    elif ($parity | not)
    then error("BLOCKED: PR title differs from commit subject")
    else "OK: commit conventions pass" end'
```

Non-zero exit with `BLOCKED: <reason>` on violation; `OK: commit conventions
pass` is the only merge-ready signal. If the commit subject violates
`sks-commit` (conventional prefix, lowercase start, trailing period) or the
PR title diverges from it, fix before merging:

```bash
jj describe -m "<plain-English subject>" \
  -m "<required trailer lines — see references/shikanime.md>"
```

then force-push and re-run the check. Required trailers (e.g. a bot co-author
line) are org-specific — see `references/shikanime.md`. The recurring
failure mode is skipping the check: a landing merged without the required
trailer because Gate 5 dumped the commit message for eyeball review instead of
deciding.

## Merge procedure

Land a lone PR with `scripts/land.py`, per Step 2. For a stacked PR, land
the TOP-most unmerged PR: `gh stack merge <top-pr> --yes --squash`. GitHub
merges that PR and every unmerged layer below it in ONE all-or-nothing stack
merge, bottom-up internally — never merge links one at a time from the base.
On a merge-queue base the command enqueues the PRs instead; the queue chooses
the merge method and `--squash` is ignored. Link base-chained PRs into a
native stack before calling it — base chaining alone is not a stack.
Org tooling state: `references/shikanime.md`.
Never force-push. **Watch and merge are two separate steps — never one
background chain.** A merge that fires unattended from a watcher is a
recurring incident class: by the time it lands, gates may have moved (new
commits, stale approval, red check). Keep the observe step separable from
the act step:

Step 1 — watch (observe-only; may run in a background terminal):

```bash
gh run watch --exit-status --repo <org>/<repo> \
  $(gh run list --repo <org>/<repo> --branch <branch> --limit 1 \
    --json databaseId -q '.[0].databaseId')
```

Re-run after each fresh push. A failing run exits non-zero — red never
merges. When it returns, STOP and re-verify the merge gates on the current
head (`gh pr view <M> --json reviews,headRefOid,mergeable`) before merging;
Step 2 binds the merge to that head.

Step 2 — merge (act; foreground, deliberate, never auto-chained to the
watch). `scripts/land.py` in this skill's directory runs from a checkout of
the repository, in three calls that each stop with the reason when a gate
fails:

```bash
python3 scripts/land.py check --repo <org>/<repo> --pr <M> --head <signed head>
python3 scripts/land.py land --repo <org>/<repo> --pr <M> --head <signed head>
python3 scripts/land.py cleanup --repo <org>/<repo> --pr <M>
```

`check` names every gate the head fails, from the pull request, its review
decision and threads, and the head's check runs. `land` re-reads the gates,
merges pinned to `--head`, and proves the landed tree: equal to the signed
tree, or equal to `git merge-tree` of the signed head onto the squash
commit's parent when `main` moved first. It sends the head commit's subject
as `commit_title` with the `(#<M>)` suffix and its body as `commit_message`,
so the trailer block rides in once whatever the repo's
`squash_merge_commit_message` default is, and reads every trailer back by
name from the landed commit. `cleanup` deletes the branch with one
`gh api -X DELETE` and reads its absence back, only once the pull request
reads merged. A pull request that already reads merged is proved without a
second merge call.

Without the script, `gh pr merge <M> --squash --match-head-commit "$HEAD"`
with `-t` and `-b` per the squash hygiene below; `-b` REPLACES GitHub's
default squash body.

> A REST `PUT pulls/<N>/merge` with only `commit_title` lands the PR body as
> the message and silently loses the DCO line. A landed commit missing a
> trailer is a defect to disclose on the issue, never to leave unmentioned —
> `main` is not rewritten.
>
> Gotcha: `gh run watch <run-id>` exits 0 even on FAIL — always pass
> `--exit-status`. It takes a `<run-id>` (no `--branch`); resolve via
> `gh run list`.
> Gotcha: never join the two with a shell conjunction — one `&&` between
> watch and merge IS the background-merge bug. The watch reports; a separate
> decision merges.
> Gotcha: the watcher's exit status is NOT a verdict — `WATCH_EXIT=0` is the
> last command's status (a trailing `grep`, a `tail`, the watch itself
> timing out), not "CI green". When it fires, always re-read the gates live
> (`gh pr checks --json bucket`, `mergeStateStatus`, `reviewDecision`) on the
> current head; the watcher only tells you WHEN to look.
> `gh run watch --exit-status` also exits 0 when a run's rows are still
> `skipping`/`pending` at watch end if the last observed state was
> non-failing — resolve the run via `gh api .../actions/runs/<id>`
> (`status=completed`) and grep the checks rows for `fail` before calling
> it green.
>
> Triage a red matrix job by its SIBLINGS, not in isolation. A bump of a
> shared input that breaks one host package while every other host on the
> same commit builds green is a runner-side fault (substituter connection
> dropped, resume at a bad offset, disk), not a defect in the change — a
> genuinely broken input fails every consumer that imports it. Confirm with
> two reads before touching code: the failed job's log for the cause
> (`gh api --allow-escape-sequences repos/<R>/actions/jobs/<id>/logs` — the
> flag is required or gh refuses the ANSI in the payload; grep for `unable to
> download`, `no substituter`, `HTTP error 41`), and a green sibling's log
> for the same store path. Both present → re-run, never patch. Re-run the
> ONE failed job (`POST .../actions/jobs/<id>/rerun`) only after the run has
> settled — the endpoint answers `403 already running` while any sibling job
> is still in flight, so a watcher on a partially-complete run cannot fix
> itself; wait for `status=completed`, then re-run.

- **Squash hygiene**: pass `-t "<PR title> (#<PR number>)"` and `-b` (see
  `sks-commit`) — gh passes a `-t` subject verbatim and uses the bare PR
  title when `-t` is omitted, and neither carries the `(#N)` suffix GitHub
  appends to default squash subjects; without an explicit `-t` the landed
  commit loses its PR back-reference (#542, #544). Never auto-concatenate
  branch commits (leaks jj's `*` / `---------` artifacts). One subject +
  required trailers (`references/shikanime.md`).
- Lone, self-approval blocked (after verbal lgtm): use `--squash --admin` —
  but only once the refusal line names no pusher. Under
  `require_last_push_approval` with empty `bypass_actors`, `--admin` is
  refused with `Repository rule violations found / require approval from
  someone other than <acct> because they were the last pusher`; that is
  not a self-approval block and no retry on that branch clears it — read
  the push-actor set first, then the committer (see the
  approval-on-head section).
- Stacked (multiple PRs off `main`): Step 2's `gh pr merge` is for a lone PR.
  For a stack, link the PRs, run Gates 2–5 for every PR the merge will land,
  then merge the TOP PR with `gh stack merge <top-pr> --yes --squash`. The
  waterfall lands that PR and all unmerged parent layers below in one
  action — never base first. Before that merge, and again after any link
  lands, recheck every remaining link's live state
  (`gh pr view <n> --json mergeable,mergeStateStatus`). A `CONFLICTING` /
  `DIRTY` link is `BLOCKED`: rebase onto the new base, re-push, re-approve,
  re-run CI, recheck until `MERGEABLE` / `CLEAN`. Stack merges cannot
  bypass merge requirements; no `--admin`.
- A draft PR refuses even an admin merge: `gh pr ready <M>` first, then
  re-read `headRefOid` and fire the head-bound merge; a `skipping` row
  satisfies CI-green — only `pending` or failed rows block.
- Squash message settings: read the repo's merge settings first —
  `gh api repos/<o>/<r> --jq
  '{squash_merge_commit_title,squash_merge_commit_message}'` — and where
  the default is `COMMIT_MESSAGES`, pass `commit_title` and
  `commit_message` explicitly on the REST merge.
- Branch protection may require linear history + signed commits (org example
  in `references/shikanime.md`); squash-merge satisfies both.

## Pitfalls

- `gh pr merge --squash` refusing `the base branch policy prohibits the merge`
  (and the REST PUT answering a bare `404`) on a PR whose every visible gate
  reads satisfied (`MERGEABLE`, rollup `SUCCESS`, `reviewDecision=APPROVED`,
  0 threads, `rules/branches/main` fully enumerated) is the **client-side
  pre-check**, not GitHub: `gh pr merge --auto --squash` lands it at once
  with nothing queued (`autoMergeRequest=null`, `state=MERGED`). Diagnose the
  identity/signature theories NOT first — a sibling PR that cleared the same
  ruleset with the same `unknown_key` head disproves both in one read; go to
  `--auto` after one refusal, not eight. **Bound: `--auto` needs the repo
  setting `enablePullRequestAutoMerge`; repos without it answer `Auto merge
  is not allowed for this repository` and there is no auto path** — in that
  case fix the rule the refusal actually names: a `verified=false
  unknown_key` head is the SIGNATURE gate, not the client pre-check. Re-sign
  the head with the author-registered key, force-push, re-run every gate on
  the new head. Re-read the refusal line each time instead of reusing the
  last session's diagnosis — different causes share the same wrapper line.
- `--match-head-commit` wants the full 40-char OID (`gh api … --jq .head.sha`);
  a typed 8-char prefix fails GraphQL coercion before any merge is attempted.
- A PRIVATE repo on a free plan answers `403 Upgrade to GitHub Pro or make
  this repository public` to every ruleset read (`rulesets`,
  `rules/branches/main`). Do not guess the gate from a sibling repo: let
  GitHub state it — `mergeStateStatus` is `BLOCKED` when a required rule is
  unmet and `UNSTABLE` when only non-required checks fail, so the status
  itself is the ruleset verdict you cannot read. Approve pinned to the head,
  merge WITHOUT `--admin`; a refusal is the gate working, a merge is proof
  the rule set allowed it.
- The mandatory approver's own stale `CHANGES_REQUESTED` is not a landing
  gate to dismiss: when a fresh APPROVED review from that same account lands
  on the current head it supersedes the old state (`reviewDecision` flips),
  so the cheapest path is a new pinned approval, never a dismissal.
- Re-signing a pushed head: amend on the same commit (`git commit --amend
  --no-edit -S` with `user.signingkey` pointed at the author-registered key
  via `GIT_CONFIG_*` env — works outside jj), then force-push with the
  EXPLICIT expected value `--force-with-lease=refs/heads/<branch>:<current
  -remote-sha>` — plain `--force-with-lease` depends on a remote-tracking
  ref that a fresh clone or never-fetched branch does not have and fails
  `stale info` even when the push is safe. A re-sign is a head rewrite:
  re-run CI and post a FRESH approval pinned to the new sha (old approvals
  bind to the old head), and re-check the push-actor set before approving.
- `jj sign -r <rev>` re-snapshots the working copy and rewrites EVERY
  descendant: the bookmark's landed sha is NOT the one the sign just printed.
  Sign each unit bottom-up (`jj log` for the ids after the last sign), push
  with `jj git push -b <branch>` — a plain `jj git push` after `jj new
  main@origin` finds nothing and prints `Nothing changed` — and resolve the
  landed head from the remote ref before any verification read; a sha
  hardcoded from the pre-push `jj log` 404s.
- Stacked PRs (GitHub stack feature, Oct 2026+): legacy `gh pr merge`, the
  GraphQL mutation, and `--auto` all refuse with "part of a stack and must be
  merged using the asynchronous merge REST API". Prefer
  `gh stack merge <top-pr> --yes --squash`, which asks GitHub to waterfall the
  whole stack. API fallback: `PUT /repos/{o}/{r}/pulls/<top-pr>/merge-async`
  body `{merge_method, merge_action:"direct_merge", commit_message, sha,
  bypass_rules}` then poll `GET .../merge-async/<uuid>` until status !=
  `pending`. `bypass_rules` is the async API's `--admin`.
- Mid-stack async merges can land the squash onto the stack-LINK base branch
  instead of `main` (empirical: merged status, commit on the child base).
  After every stacked merge, verify `main` actually advanced
  (`ls-remote` + commit log); if not, abandon re-merging children and open
  ONE stack-free PR (base `main`) with the remaining delta — watch its real
  CI, merge legacy.
- Repos whose cleanup workflow deletes PR head branches on close: a stacked
  child's BASE is the PR below's head branch, so every merge deletes the next
  PR's base → DIRTY / "Base branch no longer exists". Preempt: re-push the
  exact base SHA (raw git from the colocated checkout; jj no-ops on stale
  tracking), re-check `mergeStateStatus`, then merge.
- A `jj git fetch` after remote branch deletion abandons the local commits +
  bookmark ("no longer reachable"); `jj undo` restores them. Never fetch
  between a merge and the next push of the stack.
- Reopening a CLOSED PR whose branch was deleted: the head survives at
  `refs/pull/<N>/head`, but a raw `git push <sha>:refs/heads/<branch>` fails
  with `remote unpack failed: index-pack failed` when the local store only
  knows the sha by name — the push packs objects it does not hold. Fetch
  the preserved ref first (`git fetch <remote> refs/pull/<N>/head`), assert
  `git cat-file -t <sha>`, THEN push the branch and `gh pr reopen <N>`.
  Reopen re-runs CI on the restored head: wait for it fresh — a green
  status from before the close proves nothing. Check the PR base against
  the current `main` with a byte compare of the touched file at
  `?ref=<base sha>` vs `?ref=main` (not `?ref=<head sha>` — that is the
  PR's own diff read backwards); identical means the squash applies
  verbatim, moved means restack first. Before merging into a repo that
  deploys on push, read the workflow's `if:` on the apply job so you know
  the merge itself is the deploy, and verify the LIVE target afterward —
  not the file on main.
- Unchecked criterion — discharge or escalate, don't merge.
- Landing stacked links one by one from the base — old procedure. Merge the
  top PR with `gh stack merge` so GitHub waterfalls every parent in one action.
- Merge after new commits without re-review — approval binds to a head commit.
- Pushing after the approval lands voids it under
  `dismiss_stale_reviews_on_push`, so each follow-up commit restarts the
  whole approval cycle — an async or offline approver stalls the PR for
  hours. Batch every pending follow-up (docs sync, version bump, in-thread
  nit) into ONE push before requesting review; when a post-approval push is
  unavoidable, post the delta as a PR comment and request the re-review in
  the same breath instead of merging on the now-stale approval.
- Joining the CI watch and the merge with a shell conjunction in one
  background terminal — the merge fires unattended while gates move. Watch
  reports; merge is a separate deliberate step on a re-verified head.
- The Development link is metadata (`addCloseIssueReferences`), not a body
  keyword; with repo auto-close off (#301) merging leaves the issue open —
  close deliberately after N-of-N. Where auto-close is still on, discharge
  the ledger before merging. A tracking issue whose ledger is a TABLE of
  per-item states, not `- [ ]` boxes, discharges the same way: flip the
  landed rows to `Landed in #<PR>` from evidence and leave the issue OPEN
  while any row still reads `Not started` — the merge auto-moved its card
  to `Done`, move the card back (post-merge step 4).
- Closing the issue before the user accepts the deployed change — merge is a
  claim; wait for manual acceptance of the running/deployed state before
  discharging the ledger.
- An issue that closes MINUTES after the merge with unchecked boxes and no
  comment naming why was closed by a sibling automation on the SAME login
  (the notification sweep treats "own PR merged" as a close signal), not by
  the landing step. `state_reason=closed` is not a discharge: read
  `closed_by` + `closed_at` against the merge time, reopen with a comment
  naming the undischarged boxes, and tick boxes only from verified evidence.
  Watch for it in the post-merge read-back: the issue you left open may not
  be open anymore.
- A watcher pinned to ONE sha misreads a rolling deploy: `main` advances and
  healthy hosts legitimately move off the target, so the on-target count
  falls with nothing wrong. Track progression (Deployer sha is a descendant
  of the target) or the live object, never equality with one sha. Check the
  clock against the DEADLINE before calling a short exit a crash — a
  deadline exit reports `verdict=null` and ran its full duration.
- Open threads — reconcile first via `sks-converge`.
- A thread count read at PR-open time is stale by the merge instruction:
  a bot review lands minutes later and opens inline threads on a head
  that read `[0,0]`, so a green read taken before the bot finished proves
  nothing about Gate 4. Re-read `reviewThreads` on the merge instruction
  itself; new threads take the fix-forward path — amend, ONE push,
  re-run CI on the new head, fresh head-pinned approval, re-arm. A push
  after an approval voids it, so never approve then fix: fix, push, then
  approve.
- Queue-enforced repos: auto-merge enrollment can hang (PR sits CLEAN +
  armed with no queue entry for minutes/hours). Disable then re-enable
  auto-merge to re-kick enrollment; verify pickup via `mergeQueueEntry`
  (GraphQL) — `autoMergeRequest` reads null once enrolled and that is
  normal. The queue build adds its own minutes: poll
  `mergeQueueEntry.state`.
- A merge-queue ejection on a docs-only change means the HEAD's tree, not
  the diff: CI lints every file in the checkout, so scratch files swept
  into the commit fail a tree-walking linter (its options list names every
  file it checks — grep it for paths outside the unit's scope) and
  `removed_from_merge_queue` fires while the intended files are clean.
  Never re-arm on the same head: read `git show --stat HEAD`, strip the
  foreign paths, and re-run every gate on the new head (the sweep rule
  itself lives in sks-dev `references/git-commit-pitfalls.md`).
- Resolving a review thread takes the thread's GraphQL node id
  (`PRRT_...`), not a REST id, and the mutations have exact types:
  `mutation{resolveReviewThread(input:{threadId:"PRRT_..."}){thread{isResolved}}}`
  with the id inlined as a string literal; the pre-resolve reply is
  `addPullRequestReviewThreadReply(input:{pullRequestReviewThreadId:$t,body:$p})`
  with `$t:ID!` and `$p:String!` — `$p:ID!` fails `Type mismatch on
  variable $p and argument body (ID! / String!)` and posts nothing.

## An approval on the head that does not clear `REVIEW_REQUIRED`

Diagnose from attribution, not from the review list: an APPROVED review
pinned to the head that leaves `reviewDecision` at `REVIEW_REQUIRED` is
being discounted because the approver is counted as an author of that
commit. One read settles it —

```bash
gh api repos/<R>/commits/<head> --jq '"author=\(.author.login) committer=\(.committer.login)"'
gh api graphql -f query='query{ repository(owner:"<o>",name:"<r>"){ pullRequest(number:<M>){
  commits(last:1){ nodes{ commit{
    authors(first:5){ nodes{ user{login} } } } } } } } }' \
  --jq '[.data.repository.pullRequest.commits.nodes[0]
    .commit.authors.nodes[].user.login] | unique'
```

The read that matters is the PUSH-ACTOR SET of the branch, not the head
commit: `require_last_push_approval` discounts the approver whenever that
account has pushed to the PR branch at ANY point — the rule is evaluated
over the branch's push history, so a single push under the approver's token
poisons the branch for good, and no head rewrite, committer move, or fresh
approval clears it (the refusal keeps naming the approver). Read the set
before diagnosing attribution — one call, every push event on the branch:

```bash
BR=$(gh api repos/<R>/pulls/<M> --jq .head.ref)
gh api "repos/<R>/actions/runs?branch=$BR&per_page=30" \
  --jq '[.workflow_runs[] | .actor.login] | unique'
```

Approver in that set → the branch is dead for this approver; stop
diagnosing the commit and open a NEW PR from the exact same commit on a
fresh branch pushed only by the agent identity (same tree, nothing to
re-sign), close the poisoned one as superseded with a trail comment, move
the Development link (`removeCloseIssueReferences` + `addCloseIssueReferences`)
and the board card to the new PR. The cheapest confirmation is a
landed sibling: a PR that cleared the same ruleset with the approver's
approval and an agent-only push set proves the rule's shape without a
theory. Approver NOT in the set → the committer is the next read, and only
then is the signing-key move the remedy (below):

```bash
gh api graphql -f query='query{ repository(owner:"<o>",name:"<r>"){ pullRequest(number:<M>){
  commits(last:1){ nodes{ commit{ committer{ user{login} }
    authors(first:5){ nodes{ user{login} } } } } } } } }'
```

That path is real but narrower than the push-set one: it bites only when
the committer is the approver AND the push set is clean. Committer ≠
approver → an author re-key to the agent identity is the remedy
(mechanics in `jj-workspace-workflows` rule 15; the org email→login
mapping in `sks-commit` `references/shikanime.md`). Committer = approver
(typically `shikanime`, which owns the workstation signing key) → the
committer must MOVE, and only a signing key registered on another account
moves it: generate a dedicated key for the agent identity, register it
there (`POST user/ssh_signing_keys`, needs `admin:ssh_signing_key`; one
key cannot serve two accounts), rebuild the commit as that identity's
author AND committer, sign with it, force-push. Confirm on GitHub that
`committer.login` is the agent and `verification.verified=true` BEFORE
posting the approval — the push dismisses prior reviews anyway. Only then
approve from the operator account and merge. Do not cycle re-authors under
the same key, fresh approvals, or bypass variants: each one returns the
identical refusal line until the push set is clean. If no key can be
registered (scope withheld), THEN report the collision with the options
(a third code owner, the key, or the rule dropped).

A ruleset can tighten between two landings of the same session — compare
`gh api repos/<R>/rulesets --jq '.[] | "\(.name) \(.updated_at)"'`
against the last merge time before concluding that an approval which
cleared yesterday should clear today.

## When re-authoring cannot break the cycle

The fresh-PR recovery, mechanically: `jj bookmark set --allow-backwards
<new-branch> --revision <commit>` points a second bookmark at the SAME
commit (a sibling of the old bookmark, so `--allow-backwards` is required or
the set silently no-ops), `jj git push -b <new-branch>` under the agent token,
`gh pr create --draft` reusing the old body with a `Related: supersedes
#<old>` line, `gh pr close <old>` with a trail comment naming the poisoned
push, then move the Development link off the closed PR (it would otherwise
keep the issue's close reference on a PR that never merges):

```bash
IID=$(gh api repos/<R>/issues/<N> --jq .node_id)
gh api graphql -f query='mutation($i:ID!,$p:ID!){ removeCloseIssueReferences(
  input:{issueId:$i,pullRequestIds:[$p]}){ clientMutationId } }' \
  -f i="$IID" -f p="$(gh api repos/<R>/pulls/<old> --jq .node_id)"
gh api graphql -f query='mutation($i:ID!,$p:ID!){ addCloseIssueReferences(
  input:{issueId:$i,pullRequestIds:[$p]}){ clientMutationId } }' \
  -f i="$IID" -f p="$(gh api repos/<R>/pulls/<new> --jq .node_id)"
gh api graphql -f query='query{ repository(owner:"<o>",name:"<r>"){ issue(number:<N>){
  closedByPullRequestsReferences(first:10){ nodes{ number state } } } } }'
```

Select `clientMutationId` on the payloads — `removeCloseIssueReferences`
has no `pullRequest` field and the selection errors after the write applied.
Approvals do not transfer to the new PR: post a fresh one pinned to the
head after CI runs on the new branch.

`require_last_push_approval` turns cyclic when the mandatory approver is
also the PR author and the only other human identity pushed the commits:
neither identity can legally approve, and no author rewrite changes that
because both accounts already sit in the author set. Only then go to the
documented bypass grant flow: admin-view GET
ruleset → PUT with `bypass_actors=[{actor_id:5,RepositoryRole,always}]` →
`gh pr merge --squash --admin --match-head-commit` → PUT bypass_actors=[]
immediately → read-back must show `b: null`. The ruleset PUT 404s under
the automation identity (not admin on the repo) — run the whole
grant/restore from the owner identity.

`gh pr view --json headRefOid` can lag a force-push by seconds — resolve
the merge HEAD from `gh api repos/<R>/pulls/<M> --jq .head.sha` instead,
or the merge dies on "Head branch was modified".
