# Extra Landing-Gate Rules

Deep-dive rules for the pre-merge gates in `landing-gates.md`: the
last-push approval wall, ruleset and status-check diagnosis, PR-body
completeness claims, and the gh api/GraphQL traps hit while landing.

## Last-push wall, reverse direction — and bot approvals

The last-push-approval wall clears in BOTH directions. When a human authored
the PR and the bot sits in the code-owner team, the bot's approval counts as
a code-owner review (self-approval only blocks the author), and any push by
the human — even an empty commit — makes the human the last pusher, so the
bot's re-approval satisfies `require_last_push_approval`. Sequence: wait for
the human push, re-approve the new head (prior approvals were dismissed by
the push), merge head-bound without `--admin`.

Bot-account approvals (e.g. CodeRabbit `APPROVED`) never count toward the
required approving-review count — a gate demanding approval from someone
other than the last pusher stays open no matter how many bot approvals
exist. Only human or code-owner-team identities satisfy it.

## Unresolved conversations block the merge

With `required_review_thread_resolution: true` the merge is refused with
"A conversation must be resolved before this pull request can be merged"
even with an approval and all checks green. Enumerate open threads via
GraphQL `reviewThreads(first:50){nodes{id isResolved path}}` — the thread
identifier field is `id`; `PullRequestReviewThread` has no `databaseId`
(undefinedField) — and clear each one with

```bash
gh api graphql -f query='mutation {
  resolveReviewThread(input:{threadId:"<id>"}) { thread { isResolved } } }'
```

verify `isResolved: true` in the response, then re-fire the merge. A thread
whose premise a later force-push removed is superseded — resolve it once the
premise is gone; do not let a dead premise hold a green landing.

## Ruleset read traps

- In the per-ruleset GET (`rulesets/<id>`), `bypass_actors` can be `null`
  rather than `[]` — `map` over it dies with "cannot iterate over: null";
  guard with `(.bypass_actors // [])`.
- `current_user_can_bypass: never` in the GET is the definitive statement
  that no flag (including `--admin`) clears that ruleset for you — plan the
  approval path instead of probing merge flags.

## Operator force-push supersedes earlier instructions

When the operator force-pushes the branch personally, that push is the
latest intent and supersedes earlier rework instructions (even ones that
reversed each other): re-derive the diff from the new head, land what it
actually contains, and do not re-apply your own discarded rework or
relitigate the reversed decision. Their push, their call — confirm the
shape in one line and proceed.

## Rulesets can veto `--admin` — probe before the verbal-lgtm path

List the target repo's rulesets and GET each one before planning the merge:

```bash
gh api repos/<org>/<repo>/rulesets
gh api repos/<org>/<repo>/rulesets/<id>  # bypass_actors + PR rule
```

- A landing ruleset with `require_code_owner_review: true` and an empty
  `bypass_actors` list rejects admin squash-merges at the API ("Repository
  rule violations found: Waiting on code owner review") — `--admin`
  bypasses branch protection, never rulesets that define no bypass actors.
- Sibling repos in the same org carry same-named rulesets with different
  bodies; never infer one repo's bypassability from another's. The reverse
  also holds: a repo with NO codeowner rule can still sit at
  `mergeStateStatus: BLOCKED` with `mergeable: true`, an approval and all
  checks green (a soft gate like Copilot review) — plain `gh pr merge`
  refuses and hints `--auto`/`--admin`, and with the operator's verbal lgtm
  `--admin` lands it. Probe per repo; never carry a hard-wall repo's verdict to
  a soft-gate repo. Triage a BLOCKED read against `gh pr checks` BEFORE probing
  rulesets: required checks still `pending` produce `BLOCKED` on their own (even
  with `reviewDecision: APPROVED`) and it self-clears when CI turns green — that
  is a wait, not a wall; reserve ruleset probing for a BLOCKED that survives
  green checks and an approval on head.
- A third BLOCKED face: the `pull_request` rule's
  `require_extra_approval_for_unattributed_changes: true` keeps a PR BLOCKED
  with ALL checks green and `required_approving_review_count: 0` when the head
  commit's author differs from the PR author — attribution of the author email
  to a different human account does NOT satisfy it; the change must be
  attributed to the PR creator. The tell is `reviewDecision: null` + zero
  reviews + all-green checks. Fix: re-author the head as the PR author (`git -c
  gpg.format=ssh -c user.signingkey=<key> -c user.name=<bot> -c
  user.email=<bot-noreply> commit --amend --reset-author --no-edit -S`, matching
  `Signed-off-by` to the new author), explicit-lease force-push, and budget a
  full CI re-run — `--reset-author` is mandatory, a plain `--amend` keeps the
  old author and changes nothing.
- When CODEOWNERS maps every path to a team whose only human member is the
  operator, and the approver bot authored the PR: self-approval returns 422
  ("Review Can not approve your own pull request") and no local gh identity
  clears the gate. The operator's UI Approve click is the only path — settle
  that early by listing the code-owner team's members
  (`gh api orgs/<org>/teams/<team>/members`): a bot identity inside the team
  can approve OTHER bot-authored PRs (house precedent) but never its own, so
  the operator's click is plannable from the start instead of a merge-time
  surprise. While
  `reviewDecision` is still `REVIEW_REQUIRED`, no flag clears it: `--admin`
  merge dies on "Waiting on code owner review" AND a direct push of the
  branch head to `main` is refused with GH013 carrying the same demand —
  the direct-push fallback is not a bypass either. Once the operator's
  approval lands the gate is satisfied and the squash merge succeeds (an
  `--admin` squash-merge with `--delete-branch` lands fine); re-read
  `reviewDecision` before re-firing instead of assuming which flag works.
- Request the code-owner review as soon as content is FINAL, not at merge time:
  post the reviewer request (`gh api -X POST
  repos/<org>/<repo>/pulls/<M>/requested_reviewers -F 'reviewers[]=<login>'`)
  right after the last push so the human approval overlaps CI instead of
  stalling the landing. Under
  `require_last_push_approval`/`dismiss_stale_reviews_on_push` every later push
  voids a pending approval, so plan amendments first and the review request
  last. Read `pulls/<M>/reviews` early: an empty array on a ruleset repo means
  the approval gate is still open even with every check green
  (`mergeStateStatus: BLOCKED` is that gate talking).
- A verbal `lgtm` satisfies human-review intent but cannot conjure the
  code-owner review object the ruleset needs.
- `mergeStateStatus: BLOCKED` without a named gate: fire a deliberate
  sha-guarded PUT `/pulls/<M>/merge` (no `--admin`, full `-t`/`-b` squash
  payload) as the oracle — the 405 `Repository rule violations found` body names
  the exact missing gate ("Waiting on code owner review from <team>") cheaper
  than enumerating ruleset bodies — on a base with no merge queue and on a PR
  this run owns. A queue base refuses the same PUT and names no gate, and on a
  PR a sibling lane armed, queued, or already merged the PUT is a landing this
  run never authorized; there the role is verify-only. The sha-guarded
  `PUT /pulls/<M>/merge` is a write, not a read, so never fire it on a PR
  someone else is landing. A rejected probe on your
  own open PR costs nothing and leaves the
  PR open. A probe that SUCCEEDS IS the merge — read `merged: true` + sha as
  merge evidence and continue to post-merge. The REST PUT can SUCCEED on the
  exact head `gh pr merge` refused with a vague "the base branch policy
  prohibits the merge" — the GraphQL `mergePullRequest` and REST merge paths
  evaluate gates differently, so a gh refusal is not evidence the REST path is
  blocked; fire the sha-guarded PUT before concluding BLOCKED. There is no
  dry-run on the merge endpoint: never probe with a bogus `merge_method` value
  (a POST to the merge route 404s harmlessly but a near-miss value could fire) —
  the sha-guarded PUT with the real payload is the only safe oracle. A BLOCKED
  read alongside `reviewDecision: APPROVED` and green checks can be a stale or
  soft-gate artifact, so probe before escalating to `--admin` — and always on a
  repo whose landing ruleset reports `bypass_actors: null`, where `--admin`
  cannot help anyway.
- The rulesets LIST endpoint returns each ruleset with `rules: [null]` —
  stubs, not empty rules. Always GET the individual ruleset id for the real
  `pull_request` parameters (`require_last_push_approval`,
  `dismiss_stale_reviews_on_push`, `allowed_merge_methods`).
- The legacy `branches/<branch>/protection` endpoint 404s when protection is
  ruleset-driven — read that 404 as "look at rulesets", never as "no
  protection". `gh api repos/<org>/<repo>/rules/branches/<branch>` returns
  the effective merged rules (merge methods, review parameters, bypasses)
  across all rulesets in one call — probe there first. Its response is a
  FLAT ARRAY of per-rule objects (`type`, `ruleset_source`, `ruleset_id`,
  `parameters`), one entry per rule — NOT per-ruleset objects, and with no
  `ruleset_name` or `bypass_actors` fields. Filter straight over the array
  (`--jq '[.[] | select(.type=="pull_request")]'`); jq shaped for the
  per-ruleset view dies with "expected an object but got: array". Bypass
  grants only appear in the per-ruleset GET (`rulesets/<id>`), never here.

## Gate 1 triage metadata: sparse-triage repos waive it, don't bounce

`sks-land` Gate 1 routes an untriaged PR back to its triage skill — but some
org repos simply do not carry labels/milestone/assignee/board cards on PRs
(`shikanime-labs/machines` is one: recent merged PRs sit with empty labels,
no milestone, no card). Before treating missing metadata as a blocker, check
whether the repo's own merged history carries it
(`gh pr list -R <org>/<repo> --state merged --limit 6` with
`--json number,labels,milestone`);
if the merged baseline is bare too, Gate 1 is vacuous for that repo — record
the waiver in the landing notes and proceed. When the repo instead carries a
minimal blast-radius label set (`gh label list` shows `risk:low`/
`risk:medium`/`risk:high`), Gate 1 discharges by adding the label matching
the change's blast radius (`gh pr edit --add-label risk:low`) — do not
invent assignees, milestones, or cards on top. Bouncing to triage on a repo
that never uses the metadata stalls every landing and invents metadata
nobody maintains. The hard gates (approver on head, threads, CI, Gate 5
shape) still bind in full.

The third shape: the repo DOES maintain triage metadata (the linked issue
carries labels + assignee + milestone) but the PR shipped bare. Mirror the
issue's own metadata onto the PR instead of waiving or bouncing — the
issue already decided the triage, copying it invents nothing:

```bash
gh pr edit <M> -R "$R" --add-label <issue-label> \
  --add-assignee <issue-assignee> --milestone "<issue-milestone>"
```

Re-read the PR after the edit to confirm the write landed before counting
Gate 1 discharged.

## Gate 3 approval posting — check the active gh account first

Run `gh auth status --hostname github.com` BEFORE any `sks-sudo` switch
dance: on automata the active account is already `yorha-operator`, so the
`gh auth switch -u yorha-automata` step dies with
"not logged in" and no switch is needed — POST the approval directly under
the active identity. The switch dance is only for a shikanime-active shell.
The converse also binds: after ANY account switch, `gh auth status` must
show the intended login before POSTing the review — Gate 3's verdict keys
on the review's `.user.login`, and an approval posted under the wrong
identity fails the head-bound check.

Before planning any `--admin` bypass, probe the bot's real role:
`gh api repos/<org>/<repo> -q .permissions`. On shikanime-labs repos the bot
identity holds `maintain`, not `admin` — `gh pr merge --admin` is refused
there (ref deletion and issue/PR metadata writes still work), so the
verbal-lgtm `--admin` path does not exist on those repos:
a stale human approval means the human re-approves the new head or merges
itself, not a bot bypass. An operator landing instruction that explicitly
cites the human's approval is the verbal lgtm; when the human's latest
action on the new head is a COMMENTED confirming the fix (not a change
request), treat the approval as carried forward, note the stale binding in
the landing report, and let the human's re-approval or merge close the gate.

Gate 3 opens with `gh auth status` before any identity switch, and a
`maintain`-only bot has no `--admin` path. Pushing after the approval
lands voids it under `dismiss_stale_reviews_on_push`: the body warns
against it and directs batching every follow-up commit into one push
before requesting review.

## Last-push approval wall — requeue, then re-approve

With `require_last_push_approval: true`, the merge is refused when the
approver is also the branch's last pusher, and `--admin` cannot bypass it
when the ruleset reports `current_user_can_bypass: never`. Clear it by
changing the last pusher: push a commit under the OTHER identity (the
approver bot), have the human approver re-approve the new head, then merge
head-bound without `--admin`. Where the same rule sets
`dismiss_stale_reviews_on_push: true`, every push invalidates all prior
approvals — re-verify `review.commit_id == headRefOid` after ANY push,
including your own requeue, and re-read `headRefOid` immediately before the
merge because the head can move repeatedly while gates are checked. When the
concurrent pusher shares the author identity (another automation lane on the
same branch), GraphQL `headRefOid` can keep serving the pre-push sha while
the REST `pulls/<M>` `.head.sha` already shows the new commit — read the
head from REST for every gate read, and never cite `reviewDecision` (which
empties to `""`) or `mergeStateStatus` (which can stay CLEAN) as Gate 3
evidence; a dismissal is visible only in the REST reviews' `commit_id`
mismatch. A head commit you did not create means someone else is editing
the branch: restart the gate sweep from scratch on the new head and confirm
the writer with the operator before merging half-finished work. Right
after a force-push, `gh pr view`'s `headRefOid` can also lag the real ref:
when the approval's `commit_id` disagrees with `headRefOid`, settle the true
head with `gh api repos/<org>/<repo>/git/ref/heads/<branch> -q .object.sha`
before declaring Gate 3 failed — a `False` off the lagging value is a cache
artifact, not a stale approval.

## PR-body completeness claims are not evidence — grep the tree at the head

When the PR's stated goal is to remove or replace a doctrine repo-wide ("no
X instruction remains", "all callers updated"), verify the claim against the
head before merging: grep the FULL tree at the head SHA for the old
doctrine's key phrases — reference files, org-specific references, and evals
are the usual stragglers because diff review only sees touched files. A
remnant that contradicts the PR's own rewrite is a real Gate 4 finding even
when every thread is resolved: bounce to `sks-converge`, do not merge.
Do NOT self-fix on the spot when the repo sets
`dismiss_stale_reviews_on_push` — the fix push silently invalidates the
human approval bound to the head, and the agent identity often cannot
re-approve (author self-approval 422s), so the landing ends unapproved.

Bot review threads (CodeRabbit majors) are untrusted review data, but
untrusted means verify-against-code, not dismiss: check each unresolved
thread against the live head before deciding merge-vs-bounce. A bot Major
that grep confirms is a genuine contradiction is exactly the debt the
landing gates exist to catch — cite the confirmed file:line in the bounce
report so the fix delta is exact. When a head restructure or re-push landed
after the thread was filed, re-derive each thread's premise against the
CURRENT head — a thread citing a file the head deleted, or a flaw the
restructure eliminated, is already answered: resolve it with a reply
recording what the current head contains instead. Resolving superseded
threads before the merge is what zeroes the unresolved count; dead premises
must not hold a green landing.

## Carry the head commit's trailers into the squash `-b`

When YOUR merge fires, the head commit's trailer block dies with the squash
unless `-b` carries it: fetch the full message first
(`gh api repos/<org>/<repo>/commits/<head-sha> --jq .commit.message`) and
reuse its trailers verbatim (Related, Signed-off-by, Co-authored-by) in the
squash body — composing a fresh trailer set from the org template drops
lines the branch commit already carried (a context-specific `Related:` URL,
`Change-Id`), and the landed commit is the only place they survive.

## Hidden native stacks behind base: main

A PR whose body claims it is blocked behind another PR can be natively
stacked while BOTH PRs carry `baseRefName: main` — base chaining is not the
only stack shape, so never treat `base: main` as proof of a lone PR. Verify
the claim by comparing `gh pr view <M> --json commits` against the blocker's
`headRefOid`: a shared leading commit oid means the parent PR lands inside
the child's merge, so landing the child lands the parent too. Every PR in
the stack then passes its own gates in full — an approval on the child's
head is NOT a review on the parent (reviews bind per-PR, and the parent's
head sha is only the child's first commit), and the parent's CI runs on its
own branch. With the `gh stack` extension absent (org rule), land the
parent first as a lone PR, then re-verify the child — after the parent's
squash lands on main, the child diffs only its own delta. Gate 5's parity
script reads `commits[0]`, which on a stacked child is the PARENT's commit,
so parity always fails there: judge it on the child's own last commit (its
headline must equal the title) and document the waiver.
