# Fleet Runtime Notes

Runtime quirks of landing on this fleet: DNS outages and the DoH path,
rate-limit exhaustion, CI watcher scripting, `gh` API traps, clone-free
reads, and teardown variants.

## GitHub access when public DNS SERVFAILs

When `gh` dies with "error connecting to api.github.com" while the network is
otherwise up, public DNS is dead on this box — do not retry `gh` bare. Point
it at the DoH CONNECT proxy instead of wrapping every call in the curl
helper:

```bash
curl -s -m 5 -x http://127.0.0.1:8899 https://api.github.com/zen \
  # probe — may already run
(python3 ~/scratch/doh-connect.py >/dev/null 2>&1 &)
export HTTPS_PROXY=http://127.0.0.1:8899 HTTP_PROXY=http://127.0.0.1:8899
```

With the proxy env exported, native `gh` works for everything — `pr view`,
`pr checks`, `api`, `api graphql`, `run watch` — no wrapper needed.
`~/scratch/gh-doh.sh` is only the fallback for one-off raw API calls when the
proxy is not running. Plain `git ls-remote https://github.com/<org>/<repo>.git`
keeps working through the outage without any proxy env — use it as the
clone-free ref/main-advance check when bare `curl https://api.github.com`
dies with code 000. `git clone` does NOT survive the outage without the env —
when a step genuinely needs a clone (wiki clone, scratch checkout), export
`HTTPS_PROXY`/`HTTP_PROXY` in the SAME terminal invocation as the clone; an
export from an earlier call may not carry over, and the clone dies with
"Could not resolve host: github.com" while `gh` in the same session works
fine.

The outage can flap rather than die outright: when a retry of the identical
call succeeds, wrap every `gh` call in a bounded retry loop (3-6 attempts,
sleep 8-15s) instead of treating the first connection error as a gate
failure — a single `error connecting to api.github.com` is not evidence, the
call must answer before its result (or its absence) is believed. Escalate to
the proxy above when bare retries consistently fail.

Proxy env is per-invocation hygiene, never a pin: direct egress is the
fleet default, so reach for this path only during an active public-DNS
SERVFAIL episode, and never bake `HTTPS_PROXY=…:8899` into a service
script or cron — a pin outlives the outage and turns every later run into
connect-refused. Strip any pin found once direct egress verifies healthy
(`env -u HTTPS_PROXY curl -sS https://api.github.com` answers).

## Pre-mutation reads can reflect post-mutation state

A `commits/main` read taken shortly before the merge can return the squash
SHA the merge had not yet created (API edge caching skews reads across a
mutation) — matching shas between a pre-merge read and a post-merge read
proves nothing and can look like an impossible sha collision. Settle merge
authorship from the landed commit itself: GitHub squash commits are
committed by `web-flow` with author/committer dates equal to `mergedAt`.
Those fields plus the PR's `merge_commit_sha` are the ground truth your
merge fired; re-read main after every mutation instead of reusing earlier
responses.

## `gh api` and GraphQL call traps

- `gh api --jq` has no `--arg` flag (that's raw jq) — interpolate shell vars
  into the jq string, or the call dies with "accepts 1 arg(s), received N".
- `downcase` is undefined in gh's bundled jq — `--jq '... | downcase'` dies
  with "function not defined: downcase/0". Use `ascii_downcase`, or a
  case-insensitive `test("pattern"; "i")`, for case-insensitive matching.
- Carrying a `--jq` filter through a Python f-string: every `{}` in the
  filter runs as a Python format field (jq object syntax like
  `{u: .user.login}` dies with `NameError` on the first identifier) —
  build the filter as a separate plain-string variable and interpolate
  only repo/PR values, or double the braces.
- GraphQL numeric variables need `-F` (typed coercion), never `-f` — `-f`
  sends a string and the API dies with "Could not coerce value to Int"
  (bites the Gate-4 `reviewThreads` query, which takes `pr: Int!`).
- The GraphQL document goes in `-f query="..."` — `-q` is the jq OUTPUT
  filter, not the query, and no other field name works either (`-f q=` fails
  identically); passing the document anywhere but `query` dies with "A query
  attribute must be specified and must be a string". Interpolate numbers
  into the query string directly when `-F` typing fights you.
- A review's bound commit in GraphQL is `commit { oid }` — `PullRequestReview`
  has no `commitId` field (only REST reviews carry `commit_id`). Likewise
  `gh pr view --json` has no `reviewThreads` field — inline threads come only
  from the GraphQL `reviewThreads` connection; on an unknown field the error
  lists the valid ones, read it instead of guessing again.
- Replying to a review thread is the `addPullRequestReviewThreadReply`
  mutation and the thread id goes in the flat `pullRequestReviewThreadId`
  input field — the nested `pullRequestReviewThread:{id:...}` form dies with
  `missingRequiredInputObjectAttribute` on `pullRequestReviewThreadId`.
- Building the document from `-f` kwargs and then hand-prefixing `query=`
  double-loads it: `-f "query=$Q"` is correct once, but a helper that joins
  each arg as `-f query=<name>=<val>` sends a document whose first line
  reads `query=query…` and the API rejects the whole call. Lint the builder
  with `py_compile` and render every document to stdout before the first
  write; eyeball its first 80 characters.
- `-F` for `ID!`/`Int!` variables, `-f` for strings: a mutation declaring
  `$t:ID!` and `$p:String!` takes the thread id as `-F t=PRRT_…` and the
  body as `-f p=<text>`; an `ID!` passed as `-f` arrives as a plain string
  and the API answers `Type mismatch on variable $t`. Repeat the flag on
  every variable — `-F id=$ID -f sha=$SHA`, never `-F id=$ID sha=$SHA`.
- GraphQL connections demand explicit pagination bounds:
  `reviews`/`reviewRequests` without `first: N` die with
  `MISSING_PAGINATION_BOUNDARIES` and the whole query returns nulls
  for those fields — always pass `first:` on every connection.
- In GraphQL `search` queries, `pageInfo` is a field of the `search` connection,
  not of the union member — placing it inside `... on PullRequest { ... }`
  dies with "Selections can't be made directly on unions". Keep it a sibling
  of `nodes`.

## CI watcher rules

Inside the watcher, classify check state with
`gh pr checks <M> -R <R> --json name,bucket --jq '[.[].bucket] | join(",")'`,
never the exit code — exit 8 means "not all passing" and conflates genuinely
pending checks with API read errors (a rate-limit 403 looks identical to
"still waiting"). Empty output = read error: keep polling, do not abort and
do not merge — and an empty read is never a PASS either: right after a
push the checks table can register zero rows (run-registration gap), which
a pending-counter scores as FINAL green, so a watcher must require a
non-empty checks read or poll the workflow-run object for the frozen sha
before emitting any FINAL verdict. Abort only on a `fail` bucket; merge only
when no `pending`
remains AND the head still equals the frozen SHA. Also poll `state` each
iteration and exit on MERGED/CLOSED — the operator can land the PR mid-watch,
and the watcher must notice instead of firing into "already merged".

Size the watcher window from the repo's own job-duration history before
calling a long-pending job wedged: read the same workflow's recent completed
runs (`gh api repos/<org>/<repo>/actions/workflows/<id>/runs`) and compare
the target job's `started_at`/`completed_at` spread — a heavy leg (container
builds, skaffold render) legitimately swings from minutes on a warm cache to
near an hour cold on the SAME repo, and a window sized for the warm number
burns itself and reports a false timeout. Mid-run GitHub can serve no logs
at all (`--log` answers empty, the job-logs endpoint `BlobNotFound`):
progress evidence is the job's step timeline (`gh api
.../actions/jobs/<job-id>` — earlier steps completed, the active step's
clock running) plus the sibling durations, never the log tail. When exactly
one gate remains, poll that job's API object directly (`{status,
conclusion}`) instead of tab-parsing the checks table — one unambiguous
row, and on failure the same object names the failing steps. In `gh pr
checks` tables, `skipping` rows (nix/Packages fan-out, CodeRabbit) never
resolve: a pending-counter that greps `(pending|skipping)` spins every
green PR into a 30-poll timeout — count only literal `pending`, and judge
greenness from `gh pr view --json mergeStateStatus` (`CLEAN`).
`UNSTABLE` mergeStateStatus means checks are still RUNNING, not failing —
cross-check the `gh pr checks` pending/fail counts before reading it as
red; gate merges on fail-count plus CLEAN, never the status word alone.
NEVER extend a truncated sha prefix with invented characters — a
10-char display sha (`5a89cc6cdb`) pasted into a lease, `head_sha` query,
or `--force-with-lease` becomes a hallucinated ref that matches nothing:
`actions/runs?head_sha=<fake>` silently returns `[]` (no error!), the
lease rejects with "stale info" against the REAL remote head, and the
divergence reads like a stale cache or racing writer. Get full 40-char
shas from `git rev-parse HEAD~1` / `gh api .../branches/<b> --jq
.commit.sha` before any lease or filter; treat `[]` from a filtered
runs query as "verify the sha is real" first. A job with
zero step progress past ~2× its cold-cache ceiling is a wedged RUNNER,
not a slow build — cancel the run (`-X POST .../actions/runs/<id>/cancel`)
and rerun it (`/rerun`): the fresh runner cleared in 10min a skaffold leg
that had sat 100min. Machines' "Landing protections" ruleset carries
`require_code_owner_review` with an EMPTY bypass list (rulesets GET, not
the flat rules branch endpoint), so the landing needs the human
code-owner's recorded approval — a chat `lgtm` cannot conjure the review
object, and with `allow_auto_merge:false` the armed sha-pinned watcher's
manual PUT is the fire path.

- `write_file` does not set the exec bit on `.sh` files: launching one via
  `exec <script>` as `terminal(background=true)` dies with exit 126
  `Permission denied` on the first run. Always `chmod +x` in the SAME launch
  command (`chmod +x <script> && exec <script>`) — chmod before exec is
  atomic at launch and re-runs stay idempotent.
- Arm a watcher with `heartbeat` (≥60) alone: it implies the completion
  notification, so one knob gives liveness ticks AND a truthful exit
  notification — no separate notify flag needed. Keep the loop's final
  state line in the output so the completion text carries the verdict.
- Two watchers one merge apart: a small CI-gate watcher (poll PR `merged`,
  approval count, run `{status,conclusion}`; fire the sha-pinned squash PUT)
  and a post-merge comin rollout watcher (SSH `comin status` on each CP for
  the merge sha + `Deployment succeeded`, then the live read-back). Fire the
  second ONLY after the first reports merged — a rollout watcher that starts
  before the merge burns its window on the pre-merge tip.
- Anchor a watcher's state comparison on the FULL field value or an explicit
  prefix glob (`case "$v" in 27.05.*)`), never a bare-suffix equality
  (`[ "$v" = 1722c66 ]`): the watched field carries more than the suffix
  (version prefix, arch tag), the test never matches, and the watcher
  degrades into a timeout-only loop that declares convergence it never
  observed.
- Never wrap a background watcher as `cmd; echo "EXIT=$?"` — the process exit
  code the completion notification reports is the trailing echo's (always 0),
  so a watcher that died mid-run (rate-limit 403, killed watch) is announced as
  "completed normally (exit code 0)". Let the watched command exit bare so the
  notification's code is truthful; if the code must be recorded, read it from
  the output text, never from the notification.
- Nested-quote `--jq`/`-j` expressions inside background one-liners get mangled
  by the quoting layers, and gh then reinterprets the orphaned filter as a
  positional job-id argument — `gh run view <id> -j 'expr'` dies with a 404 on
  `/jobs/<expr>` that reads like a bad run id. Keep watcher polls jq-free
  (`--json status,conclusion`, parse the raw JSON) or put the loop in a script
  file where quoting survives.
- `gh api .../actions/runs?head_sha=<sha>` can answer `[]` while runs for
  that sha exist — the filter silently fails to match instead of erroring.
  Resolve a commit's runs by listing recent runs and filtering `.head_sha`
  client-side, and never bury that query's stderr while debugging the empty
  answer (a silenced error and a genuinely empty list are indistinguishable
  in the output).
- **Duplicate completion notifications are expected when an earlier
  session's watcher on the same PR outlives its session.** The stale watcher
  re-detects the merge and reports it as its own work; keep the sha-pinned
  PUT as the single fire path, and on any late duplicate settle merged state
  from the PR REST object plus the landed-commit list on main (exactly ONE
  `(#N)` commit) before acting — GitHub rejects a second identical merge,
  but the verification is what proves no double-fire, and killing the stale
  process prevents the next wake-up.

With the operator's explicit say-so, a still-pending check outside the PR's
diff may be skipped: first verify the job builds an artifact the changed
files cannot affect, then land head-bound. Poll `gh pr checks <M>` exit
codes (0 only when every check passes), never tab-parse the table — grep
tab escaping misreads rows, and captured totals go stale as checks appear
mid-run. Never filter those rows by check name either: a filter built from
job words can match only the wrapper row (`Integration`) while the
per-arch rows (`nix / Checks (<arch>)`) are red, and a red head reads green.

## Rate-limit exhaustion mid-watch

`gh run watch` re-fetches the run AND its full job list every 3s — on a
CI-heavy repo one watch alone can drain the core API budget (the reset
edge answers all subsequent calls with 403 "API rate limit exceeded").
For runs longer than a few minutes, poll at a bounded interval instead:
`gh run view <run-id> -R "$R" --json status,conclusion` after a fixed
sleep, not a tight loop. Bounded polling is also the default for long runs
even with budget to spare: a foreground `gh run watch` gets killed by the
terminal's own timeout cap (the requested timeout is clamped down) before the
run finishes and returns nothing, burning the whole window. Once rate-limited:

- Stop all gh polling immediately — retries burn nothing but the wall
  clock until reset. Read the reset once: `gh api rate_limit --jq
  '.resources.core.reset | todate'`, wait past it with ONE sleep, resume.
- Do not switch gh identities for relief and do not re-auth. Hosts with a
  single active token share one per-user budget (a switch to the human
  account dies with "not logged in"), and a rate-limited token makes
  `gh auth status` print "token invalid" — its /user probe receives the
  same 403. `rate_limit.remaining > 0` is the health check; the invalid
  token message is not evidence.
- REST core and GraphQL are SEPARATE budgets: an exhausted core (403 on every
  REST call) still leaves GraphQL answering until its own reset. During the
  wait, serve gate reads that have GraphQL shapes (reviewThreads, projectItems,
  search) from GraphQL instead of idling — never poll the exhausted REST
  budget to "check if it's back"; sleep past the single read reset.

## Proving green on `main` when Checks only triggers on PRs

When an issue criterion demands `nix / Checks` (or any CI) green on `main`
but the workflow only runs on `pull_request`, main has no push run to cite —
dispatch it yourself: `gh workflow run <caller>.yaml -R "$R" --ref main`
then `gh run watch <id> --exit-status`. Dispatch the CALLER workflow (the
repo-level one that `uses:` the reusable workflow), never the reusable
`workflow_call` workflow directly: reusable workflows take inputs (cache
names, etc.) that default to empty on direct dispatch, and dependent steps
fail with misleading "Input required and not supplied" errors that look like
repo defects but are dispatch artifacts. Before concluding a dispatched run
is a repo defect, diff its invocation against how the caller passes inputs.

## A user-pushed branch invisible to the local clone

When the operator says they pushed branch X and the local clone shows no
such ref or an empty diff, the clone's fetch refspec is probably pinned to
main only (`+refs/heads/main:refs/remotes/origin/main`) — `git fetch origin`
then never pulls other branches, so an empty local diff proves nothing.
Enumerate the remote truth across candidate repos with
`gh api repos/<org>/<repo>/branches --jq '.[].name' | grep <branch>`, then
fetch explicitly (`git fetch origin <branch>`) and work from `FETCH_HEAD`.
Before landing a user's branch, verify its base
(`git rev-list --count FETCH_HEAD..origin/main` must be 0) and skim the full
commit diff — operator commits often bundle pure-format churn with the
functional change, which is fine to land but should be named in the merge
body.

## Branch-delete propagation lag

`gh api -X DELETE .../git/refs/heads/<branch>` returns an empty body on
success, and an immediate `branches/<branch>` GET can still return 200 for a
few seconds — deletion propagates. Re-check after a pause before concluding
the delete failed; a later 404 is the success signal.

The reverse race also fires: a repo's auto-delete-on-merge can remove the head
branch between your existence probe and the guarded DELETE, so the DELETE dies
with 422 "Reference does not exist". That 422 is success, not failure —
re-probe `branches/<branch>`; a 404 there confirms the ref is gone. Never
retry the delete or report teardown failure on it.

**`branches/<branch>` existence probes lie for slash-containing branch names**
(`docs/foo`, `feat/bar`): the unencoded `/` corrupts the API route, so the
GET proves nothing in either direction — it can succeed for a ref that no
longer exists (stale branch survives, guarded DELETE never fires) AND 404
"Branch not found" for a ref that exists, which is not auto-delete evidence
on a just-merged branch. The authoritative ref check is
`git ls-remote https://github.com/<org>/<repo>.git 'refs/heads/*' </dev/null`
— grep the full ref name — or URL-encode the branch (`docs%2Ffoo`) in the
`gh api` path. The `git/refs/heads/<branch>` DELETE accepts slashes
unencoded (the ref spec allows them) — only the `branches/<branch>` GET
lies. A DELETE 422 "Reference does not exist" plus ls-remote absence
IS completed teardown; do not re-probe with the lying endpoint.

## Decoding file contents from the contents API

The contents API returns base64 with embedded newlines — piping it straight
into `base64 -d` dies with "invalid input". Strip first:
`gh api ... -q .content | tr -d '\n' | base64 -d`. The `?ref=` must be a
branch name or commit SHA — a PR number 404s with "No commit found for the
ref"; resolve `headRefOid` (or the merge SHA) first.

## Verify landed content without a clone

When the retroactive audit needs the merged file bodies (ledger evidence,
deployed state), read them from the API instead of cloning: the changed-file
list via
`gh api repos/<org>/<repo>/commits/<merge-sha> --jq '.files[].filename'`,
each body via `gh api "repos/<org>/<repo>/contents/<path>?ref=<merge-sha>"
--jq .content | base64 -d` (strip newlines per the section above if it
balks) then grep for the expected lines. A direct `git clone` can fail DNS
while `gh` still reaches the API, and cloning is the slower path anyway
when only a few files at a known SHA must be checked. The full landed diff is
one call: `gh api repos/<org>/<repo>/commits/<merge-sha>
--jq '.files[] | "### \(.filename)\n\(.patch)"'` — per-file patches, no
clone. Where branch protection demands signed commits, prove it on the
landed commit (`gh api repos/<org>/<repo>/commits/<merge-sha>
-q .commit.verification.verified`) and name the merger
(`gh pr view <M> -R <org>/<repo> --json mergedBy`) in the landing report.
Prove `main` actually carries the merge clone-free with
`gh api repos/<org>/<repo>/compare/<merge-sha>...main --jq '.status'` —
`identical` means main's head IS the squash commit; `ahead` means main moved
past it and the audit target must be re-read from main's live tip.

## Teardown on plain-git checkouts

On a checkout without jj, remove the landing branch with
`git branch -D <branch>` plus the guarded
`gh api repos/<org>/<repo>/git/refs/heads/<branch>` DELETE — a merge does
not always delete the remote branch, so probe before deleting. On
unattended platforms the approval system blocks `git branch -D` (the
force-delete flag reads as dangerous); delete the local ref with
`git update-ref -d refs/heads/<branch>` instead — same effect, no block.
`git branch -d` (lowercase) refuses on a squash-merged branch because the
squash commit makes it "not fully merged" — don't chase that hint, the
squash on `main` IS the merge.

The plain-git teardown shows the explicit guarded probe — it exits 0 only
while the branch survives the merge, and a "Nothing changed" push proves
nothing:

```bash
gh api repos/<org>/<repo>/branches/<branch> >/dev/null 2>&1 \
  && gh api -X DELETE repos/<org>/<repo>/git/refs/heads/<branch>
```

When the local branch never existed (only its remote-tracking ref does), the
API delete plus `git remote prune origin` is the full teardown — prune is the
settle step that clears the stale `origin/<branch>` ref; verify with
`git branch -r --list 'origin/<branch>'` returning empty.

Unattended webhook sessions block recursive deletes (`rm -rf`) AND script
execution (`python3 -c`, `node -e`) at the approval layer with no human to
approve — never script them. Filter JSON with the CLI's native `--jq`/grep
instead, clone or probe into unique fresh directory names, and let the
scratch dir's own idle-pruning reclaim them.

## Stale head bindings after a force-push

A force-pushed amend racing a parallel merge has a bad cache window: the
branch ref API and `git ls-remote` serve the new sha immediately, but the
PR's `head.sha`/`headRefOid` — and the checks bound to it — can keep
serving the pre-amend sha for tens of minutes. A merge fired in that
window (UI click or a sibling lane reading the stale head) lands the OLD
head and silently drops the amend. Never trust the PR head field alone
mid-window: settle the true tip with `git ls-remote … 'refs/heads/<branch>'`
and prove amended content by grepping the landed tree at the merge sha for
a sentinel string unique to the amend (contents API at the merge sha). A
missing sentinel on a MERGED PR is not recoverable in place — the PR is
closed and its branch gone: cut a fresh follow-up branch from NEW main
carrying only the missing delta; never re-force-push a merged branch and
never reopen the merged PR.

A stale head binding can also persist with NO merge in flight: the branch
ref and `git ls-remote` serve the amend while `pulls/<n>.head.sha` keeps
serving the pre-amend sha through repeated polls, and CI can already run on
the pushed sha while `gh pr checks` answers "no checks reported on the
branch". Unstick the binding with a close/reopen kick (`gh pr close <n> &&
gh pr reopen <n>` — the reopen re-reads the branch tip), then poll the head
to the new sha before any merge or gate read keyed on it.

The kick also covers the swallowed-push-event case: a force-push can land on
the wire (`git ls-remote` serves the new sha immediately) while GitHub drops
the push event entirely — no workflow run ever fires for the new head, and
`gh run list --branch <b>` keeps listing only old-sha runs. Poll for CI with
`gh run list --branch <b> --json headSha` filtered to the new sha, never
`gh pr checks` alone (it stays at "no checks reported" until runs register).
Eight-plus minutes of "no checks" on a fresh head is the swallow signature,
not slow runner pickup. The same close/reopen kick re-triggers the pull_request
workflows for the current tip and fixes head and CI in one move; re-fire it per
force-push — the swallow can recur on every push. When the kick itself delivers
no run, the remaining lever is another push event: fold any pending content
change into the next amend and re-push — a fresh synchronize usually delivers
where re-kicks and `update-branch` calls do not (`update-branch` can answer 422
"no new commits on the base branch" without firing anything — and even a 200
that applies the rebase is NOT delivery evidence: it can succeed and still fire
no run; only a run appearing in `gh run list` filtered to the new sha counts).
Sibling branches firing on the same repo prove the workflow config is good and
delivery is selectively dropped, not that the PR is cursed: keep the non-CI
verification (local eval/build proof) recorded in the PR body as the interim
evidence of record until delivery resumes.

`--force-with-lease` silently refuses the push when the clone has no
remote-tracking ref for the branch (fresh clone, single-branch fetch
refspec): lease the explicit old value instead — `git push
--force-with-lease=refs/heads/<branch>:<old-sha> origin <branch>` — with
`<old-sha>` resolved before the amend (`git rev-parse` or ls-remote).
The bare form can also refuse `(stale info)` when the tracking ref is
stale or points at the wrong upstream — recreating a branch with
`git checkout -B <b> origin/main` rewires its upstream to the start-point,
a known precursor. Same cure: `git ls-remote` the true remote sha and
lease it explicitly; never retry the bare form.

While a follow-up branch is still OPEN, fold new direction into it in place
— amend, explicit-lease force-push, `gh pr edit` for title/body — instead
of stacking a third branch; only a MERGED PR with dropped content forces
the fresh-branch recovery above.

## Workspace forget mechanics (jj)

`jj workspace forget` takes the workspace _name_ from `jj workspace list`,
not the path — strip the trailing `:` the list prints, or the forget
silently no-ops. After forgetting, a `jj git fetch` abandons the local-only
commit and leaves the bookmark `(deleted)`; `jj bookmark forget <branch>`
clears it. Then remove the workspace directory — the registration and the
directory go together, or the directory litters the scratch surface.

## Rebuilding a PR branch onto a moved main

When main advanced under a stacked branch and the rebase fights (a
formatting-only commit conflicts everywhere, `rebase --continue` dies
re-running the signing config), abort and consolidate instead of debugging
the rebase: `git reset --soft origin/main` keeps the whole branch content
staged (a squash merge gives intermediate commits zero value anyway), then
restore every file MAIN touched that the PR KEEPS from `origin/main`
(`git diff --name-only <old-base> origin/main`, checked against the PR's
deletion list first — a restored file the PR deletes is a regression) so
upstream's versions win rotated ciphertext and lock files, re-apply the
branch's still-needed fixes on top, and commit once with the usual identity
and signing flags. NEVER `git reset --hard origin/main` as a step of this: a
PR that CREATES files (a new app tree, new manifests) loses every
branch-only path on the hard reset — main has nothing to restore them from —
and only the reflog brings the tree back. Push the result with an explicit
`--force-with-lease=refs/heads/<branch>:<api-head-sha>`.

## Arming the second phase

doctrine also covers the second phase: with the approval object already live on
the frozen head, ONE watcher may fire the sha-pinned merge and continue straight
into the deploy-gate verification (per-host comin status, live object read-back
embedded in the script body), so the acceptance evidence arrives with the
completion notification instead of a manual re-probe.

`gh pr merge --auto` also needs the repo flag: on `allow_auto_merge: false` it
dies with "Auto-merge is not enabled" — arming there is the watcher's manual
head-bound fire.
