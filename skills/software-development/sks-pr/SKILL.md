---
name: sks-pr
description:
  "Use when opening a PR in a target-org repo: push to origin,
  --head branch, plain-English title, issue linkage, parity with commit,
  pre-submit isolation gate, no verification-only PRs, opens as a draft."
version: 0.3.2
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - github
      - pull-requests
    related_skills:
      - sks-commit
      - sks-sudo
      - sks-pr-resolve
      - sks-pr-ready
      - sks-land
      - sks-context
platforms:
  - linux
  - macos
  - windows
---

# PR Creation

Open PRs against the org repos (scope per `references/shikanime.md`):
push to `origin`, open with `--head <branch>` (bare — add `<org>:` only for
a fork branch), base `main`, plain-English (or `doc:`) title, issue linkage.
Repo enforcement (branch protection, CI, hooks) is detected per repo.

## Plan lookup

Before working an item, read the `sks-plan` that produced it and use its unit
table and dates. The plan owns Start date and Target date; never replace them
with a guess. If no plan exists, say so and route the item back to `sks-plan`
before proceeding.

## When to Use

- "Open a PR in a target-org repo."
- "Ensure issue linkage before creating a PR."
- "Push to origin and land via plain `gh pr` (`gh stack` for stacking, plain
  `gh pr merge` for landing)."
- The trigger is the act of opening a PR in an org repo, not being asked
  to "open a PR": when a fix session ends with a push, run this whole
  procedure unprompted — template-probed body, `--draft`, isolation gate,
  duplicate check, triage. Retrofitting the gates after the fact (body
  rewritten to the template late, triage deferred, no draft state) reads
  as an unmanaged PR and costs an extra edit round per gate.

## Gate: no verification-only PRs

Never open a PR whose only payload is a probe — an inert value flip, a
test annotation, a canary change — to watch automation (CI, Flux GC,
webhooks) react. Prove runtime behavior with live cluster/API reads plus
local render evidence instead, then delete the branch without landing
anything. A PR must change the repo's intended steady state; if the
mechanism already exists in-repo, the change is nothing, and "nothing"
lands as nothing. Close such a branch the same turn
(`gh pr close --comment <reason> --delete-branch`), and record the
live-read evidence on the owning issue instead of a merge.

## Internal policy: push to origin

All PRs open from `origin` (the cloned org repo). Push the branch to `origin`
and open with the bare `--head <branch>`: `<org>:<branch>` is a fork
cross-reference, so on a branch that already lives in the base repo GitHub
looks for a fork named `<org>` and fails with "No commits between … Head ref
must be a branch". Use the `<org>:` prefix only when the branch lives in a
fork. Where the local clone path and the gh remote disagree on owner spelling
(see `references/shikanime.md`), trust the gh remote as canonical.

## Prerequisites

- `gh` authenticated; active identity is a collaborator with push right. Do NOT
  `gh auth switch`; push to `origin` directly — `sks-sudo` owns identity
  switches when one is genuinely required.
- Linked issue exists and is triaged (entry gates owned by `sks-issue` →
  `sks-issue-triage`; an untriaged issue routes there before this skill
  proceeds); verify it matches the change
  (`jj file annotate` / `jj show <commit>` if unsure).
- Branch pushed to `origin` before opening.
Deep detail (squash/author/sign a finalized commit, content verification, and
the full pitfalls list) lives in `references/squash.md` — load it before
squashing or when diagnosing a squash/force-push/rebase failure.

## Org PR conventions

Title parity with the commit subject, body headings, reviewer
fill-empty, draft policy, and repo-class adaptation (semantic-release,
templates, queue-enforced repos) are tabulated in
`references/pr-conventions.md` - read before authoring the PR body;
the repo's own conventions win where they diverge.

## Procedure

### 1. Branch + commit

- Feature branch off `main` (e.g. `fix/rwx-nfs-v4.0`). `main` is protected on
  some repos (see `references/shikanime.md`) — never commit directly to
  `main`.
- Cut every branch from a freshly fetched `origin/main`: `git fetch origin
  && git reset --hard origin/main` BEFORE `git checkout -b`; a branch cut
  from stale local main ships an already-merged older commit into the PR
  as dangling baggage.
- Commits per `sks-commit` (plain English / `doc:`; repo hook policy wins).

### 2. Rebase onto `main` + isolation gate (MANDATORY before any push)

Every PR carries ONLY its own change set. Before pushing, verify both:

1. **Isolation** — the change set is exactly the intended files, no
   foreign/dangling files from parallel agents or interrupted sessions.
   - jj: `jj diff -r @ --stat` is the gate; `jj file list -r @` prints the
     WHOLE tree, not the change set, so filtering it yields every file and a
     false positive. Scope = the diff stat, nothing else.
   - jj dirty check: `jj log -r @ --no-graph -T 'if(empty, "", "dirty\n")'`
     plus `jj diff -r 'main@origin..@' --stat` (git checkouts:
     `git status --porcelain --untracked-files=all` and
     `git diff --stat origin/main..HEAD`). Orphan commits from other sessions
     that sit on no remote branch must not ride the PR: `jj new main@origin`
     and build there, never on top of an unpushed sibling.
2. **Conflict-free base** — the branch descends from the PR base with no
   conflict markers.

```bash
jj rebase -d main
```

- Conflict or `<<<<<<<` markers: STOP. Resolve (keep `main`'s additions AND the
  fix), then `jj squash` / `jj resolve`. Never push conflict markers.
  Remote cross-check: `gh pr view <N> --json mergeable,mergeStateStatus` —
  `CONFLICTING`/`DIRTY` = real conflict; `BLOCKED` = pending CI, not
  conflict.
- `jj rebase` rewrites commits and drops signatures (jj auto-sign does not fire)
  — re-sign with `jj sign -r @` and re-point the bookmark
  (`jj bookmark set <branch> -r @`) before pushing (see `sks-dev`).
- Any rewrite of an already-pushed commit (rebase, `jj describe`, squash)
  leaves the bookmark on the OLD commit; a bare `jj git push -b <branch>`
  then reports `Nothing changed` while the PR head stays stale. Always
  `jj bookmark set <branch> --allow-backwards -r @` before the push, then
  read the remote head back through the API, not `git ls-remote` (a
  jj-native clone has no git remote). Before the amend, confirm the live
  PR head still equals the commit you are rewriting — compare the PUSHED
  commit, never `@` (the working copy is always one describe ahead). When
  the live head has MOVED, another session is writing this branch: stop,
  read the new head through the API (author, subject, files, parent)
  before any write, then layer your change ON TOP of it (`jj git fetch` →
  `jj new <branch>@origin` → edit → describe → push as a forward move).
  Never rewrite, amend, or force-push a branch another session is pushing
  to; a forward commit costs one extra squash and keeps their work intact.
  When the moved head already delivers the same intent as your local
  unpushed fix (read its author, subject, and files first), DROP yours
  instead of stacking — pushing a duplicate lands two commits for one
  change and costs a review round to untangle.
  Same subject and author-date but a different sha means they rebased the
  stack — `jj rebase -r <your-change> -d <branch>@origin` re-seats your
  commit on the rebased head without redoing it. A same-sha guard on every
  push (`gh api .../git/ref/heads/<branch>` equals your parent) is what
  catches the move; check it immediately before the push, not once at the
  start of the edit.
- **A correction that reverses a design rests on a premise — test the
  premise before undoing the work.** "It is random like X, so drop the
  guard" is a claim about how an identifier is built, not a fact. Read the
  mint site (grep the FUNCTION that composes the id, not the literal
  prefix — ids are assembled at runtime) and measure against the live
  store (version nibble, duplicate count, time ordering) before reverting.
  Report the evidence with the revert either way: a reverted guard that
  was load-bearing is worse than a push that waits one turn. When the
  premise is only partially true, surface the choice to the operator
  instead of picking — "park it" is a legitimate outcome and means: close,
  do not merge, and restore every backport to `main`.

### 2b. Duplicate / stack check (MANDATORY before `gh pr create`)

Run BOTH PR-template probes before drafting any body, not after the first
push — the repo-local probe alone misses an org-level template, and a PR
opened in the fallback shape has to be reshaped after the fact:

```bash
ls .github/PULL_REQUEST_TEMPLATE* 2>/dev/null || echo "no repo template"
ORG=${REPO%/*}
gh api repos/$ORG/.github/contents/.github --jq '.[].name' 2>/dev/null \
  | grep -i pull_request_template || echo "no org template"
```

Org template present → its headings win verbatim, even when recent merged
PRs in that repo used a different shape (they predate it or skipped it). Probe
template exists → reshape with `gh pr edit --body-file` before reporting done.

Same bar as `sks-issue` step 0, on the PR side. Search open AND recently-closed
(~30d) PRs by title keywords before opening ANY new PR:

```bash
gh pr list --repo "$ORG/<repo>" --state all \
  --search "<title keywords> updated:>=<30 days ago>" \
  --json number,title,state
gh pr list --repo "$ORG/<repo>" --state open --json number,title,headRefName \
  --jq '.[] | "\(.number)\t\(.title)\t\(.headRefName)"'
```

- **Duplicate (halt)** — an open PR with a near-identical title already
  delivers this change (same files/intent): HALT, report the `#N`, do NOT
  open a second PR. Push your revision onto that PR's branch or comment
  instead. A recently-closed PR with an identical title+body means the work
  already shipped or was rejected — halt and surface it to the operator;
  never silently re-open it.
- **Stack required** — an open PR touches the same area and your change depends
  on it (or conflicts without it): base your branch ON that PR's head branch,
  not `main`. Open yours `--base <their-branch>` (re-base to `main` after theirs
  lands). Record both PR URLs in `## References`.
- **Neither** — proceed with `--base main`.

### 2c. Push to origin + open PR

```bash
ORG=<org>
jj git remote add origin "git@github.com:$ORG/<repo>.git" 2>/dev/null || true
jj bookmark track <branch> --remote=origin
jj git push --remote origin
gh pr create --repo "$ORG/<repo>" --base main --head "$branch" \
  --title "TITLE" --body-file <body-file>   # body: queried template or
                                            # fallback shape; issue link =
                                            # Development metadata added at
                                            # triage, not a body line
```

Always pass `--head` explicitly: without it `gh pr create` can abort with
"you must first push the current branch" right after a successful push —
on a brand-new branch or a `--repo`-addressed repo gh cannot infer the
head; pass `--head <branch>` instead of re-pushing.

PRs assign no reviewer at opening: the repo's CODEOWNERS auto-requests
the owners. Only `sks-pr-triage` requests a reviewer, and only when the
PR carries none (`references/shikanime.md`).

Use `--draft` at creation — every PR opens as a draft. The promotion gate
train belongs to `sks-pr-ready`; this skill does not flip the draft. A
draft is a holding state, not a park: in repos whose CI workflow skips
draft PRs (the skills repo's `Integration` workflow — check runs report
`skipped` and `gh pr checks` prints nothing) a parked draft can never
satisfy the green gate; flip to ready via `sks-pr-ready` as soon as the
change itself is complete, and hold the PR in draft only while the change
is still incomplete.

### 2d. Verify mergeable after submit

```bash
gh pr view <N> --repo "<org>/<repo>" --json mergeable,mergeStateStatus
# expect mergeable="MERGEABLE"; "CONFLICTING" = rebase didn't take,
# "BEHIND" = main advanced (rebase again)
```

GitHub's `mergeable` is computed lazily — a fresh `jj rebase -d main` + re-push
forces recompute. Don't declare done on stale `CONFLICTING`.

After the push, `gh pr view <N> --json commits` must list EXACTLY the
intended commit(s) before `gh pr ready` — a foreign commit in the list
means rebase the branch, not merge-and-apologize.

Read the pushed commit's signature through the API, not locally:
`gh api repos/<org>/<repo>/commits/<head-sha> --jq '.commit.verification.verified'`
must be `true`. Verify the remote head equals the local bookmark head the same
way (`.../git/ref/heads/<branch>`), and grep the CI log for warnings the
green check still carries — a passing `test` step can emit a drift or
deprecation warning that the pass/fail column hides.

### 2e. On revision (PR already open): reconcile review threads

New commits void prior review. Before done: (1) load `sks-pr-resolve`, drive
every thread to resolved — address pertinent in diff, discard non-pertinent with
a one-line comment, never silently; (2) re-run `sks-review` if logic changed;
(3) verify the issue's DoD ledger is still N-of-N against the new head.

### 3. Apply triage metadata

Run `sks-pr-triage` (#N) as part of the same pass, not a follow-up turn:
the agent opening the PR is also the triager, a PR posted and reported
done before triage is the failure the operator corrects, and a later
triage turn may never fire. It sets every empty determinable field
(labels, assignee, milestone, project,
reviewers). Rules live in `sks-pr-triage`; don't re-derive here. Labels
can ride creation — assignee, milestone, project, reviewers exist only
after this step. A labels-only PR is the known miss, not a triaged one;
the verification read-back must cover every class or triage did not
happen. NEVER FORGET to self-triage.

### 3b. Development link (the sidebar edge, not the body line)

`Refs #N` in the body is a textual cross-reference; the Development sidebar
is a separate GraphQL edge. Set it explicitly and read it back from the PR:

```bash
PRID=$(gh api graphql -f query='{ repository(owner:"<org>",name:"<repo>"){
  pullRequest(number:<PR>){ id } } }' --jq .data.repository.pullRequest.id)
IID=$(gh api graphql -f query='{ repository(owner:"<org>",name:"<repo>"){
  issue(number:<ISSUE>){ id } } }' --jq .data.repository.issue.id)
gh api graphql -f query='mutation($pr:ID!){ addCloseIssueReferences(input:{
  issueId:"'"$IID"'",pullRequestIds:[$pr]){ clientMutationId } }' -f pr="$PRID"
gh api graphql -f query='{ repository(owner:"<org>",name:"<repo>"){
  pullRequest(number:<PR>){
    closingIssuesReferences(first:5){ nodes{ number } } } } }' \
  --jq '.data.repository.pullRequest.closingIssuesReferences.nodes[].number'
```

The read-back is the PR's `closingIssuesReferences` — it must print the
intended issue and nothing else. Remove a wrong edge with
`removeCloseIssueReferences(input:{issueId, pullRequestIds})`, the same
shape.

## Post-steps

- **Protected `main`** (repos listed in `references/shikanime.md`): a
  separate approving review may be mandatory; don't self-merge if blocked.
- **Merging**: on self-approval-blocked repos, use
  `gh pr merge --squash --admin -b "<clean body>"` (admin required; no `-m` on
  current `gh` — pass body via `-b`, see `sks-land`). Land with the merge
  body, never an empty `-b`: the required merge trailer goes in that
  body (rule and body-shape conventions in `references/shikanime.md`),
  and a merge body missing the trailer fails the repo's AGENTS
  enforcement after landing, which is not fixable in place. Other repos:
  merge per allowed strategy once green + reviewed.
- **CODEOWNERS-gated repos** (`machines`, `knix`): agent merges are
  blocked from every direction and `--admin` does NOT bypass — read
  `references/landing-protections.md` before attempting any merge
  variant, and surface the approve link instead of retrying variants.
- **Direct landing**: user authorizing "push to main" / "land it" overrides the
  PR path — push directly, don't open a PR.
- **Docs follow-up**: if this PR changes user-facing behavior or adds a feature,
  plan a `sks-doc` update after merge: write the canonical detail in the repo's
  `docs/`, then update the wiki index to link it.

## Verification

```bash
gh pr view <N> --repo <org>/<repo> \
  --json title,baseRefName,body,labels,assignees,milestone,projectItems,reviewRequests
```

Confirm base is `main` (or repo default), title is plain-English/`doc:`, body
links the correct issue, and `mergeable="MERGEABLE"` (step 2d). Step 3
read-back covers every class — labels non-empty, assignee per
`sks-pr-triage`, reviewer requested when CODEOWNERS left none, board
card when one exists, milestone null only as a seen decision. Labels
alone are the known miss, not triage; a PR failing any class is
untriaged — run `sks-pr-triage` before reporting done.

## Pitfalls

- **Step 2b missed a re-issue of the same unit.** Two PRs were opened with
  byte-identical title and body; the duplicate was closed after a full CI
  churn — merged in shikanime-labs/skills #589, its twin closed as #584.
  An open-only enumeration does not catch it: a near-identical title against
  an open PR, or an identical title+body against a recently-closed one, is a
  halt, not a second `gh pr create`.

- **`nix build` in the repo root drops a `result` symlink that jj
  auto-tracks into the change.** `nix build` writes `result ->
  /nix/store/<drv>` into the CWD; in a jj repo the new file enters the
  working-copy commit immediately — a later push ships it even though the
  isolation gate ran earlier. One diagnostic build turns a scoped 4-file PR
  into a 5-file merge. Rule: run `nix build`/`nix flake check` with output
  out of the working tree, or re-run the isolation gate (`jj diff -r @
  --stat`, step 2) after any build command and before the final push —
  `rm result` when it appears. Never absorb it with a `.gitignore` line
  inside the same PR: an unrelated ignore rule breaks isolation the same
  way the symlink did ( landed exactly this way in shikanime-labs/machines
  #1705; cleanup in #1709).

- **A push dismissed the approving review, and CI had not run on the new
  head.** Every push to a protected branch voids the pinned approval
  (`dismiss_stale_reviews_on_push`) and the new head starts with no CI
  result. After the push: re-approve pinned to the NEW head from the
  non-pusher identity, kill any watcher polling the old head (it would
  report a stale green), arm a fresh one, and merge only on a green that
  names the new head. `mergeStateStatus=UNSTABLE` is pending CI, not a
  defect; `reviewDecision` lags GitHub's recomputation by one read — the
  reviews list (`.../pulls/N/reviews`) is the truth.

- **`gh pr merge` refuses a DRAFT with "Pull Request is still a draft
  (mergePullRequest)", and gh prints the base-policy line ("base branch
  policy prohibits the merge") for ANY non-mergeable state.** Read
  `isDraft` and `mergeStateStatus` in the same pre-merge read as
  `state,mergedAt,headRefOid` before choosing a strategy: `--admin` does
  NOT bypass draft state (the refusal sits at the GraphQL layer), so the
  retry-with---admin reflex is wasted on a draft — `gh pr ready` first,
  then re-read CI, because the ready flip triggers the workflows that
  skip drafts and a green verdict must name the new run.

- **A CI→merge watcher loop can exhaust the shared login's REST budget and
  then read its own 403s as CI failures.** A check-run poll every 60s costs
  ~120 calls/hour against the same 5000/hour budget the session's writes
  share; when the cap hits mid-wait, the API error JSON flows into the
  guard and `jq 'select(.conclusion == "failure")'` coerces the error
  object truthy — the watcher aborts a green PR "with failures" that never
  ran. Export `GH_TOKEN="$(gh auth token --user <other-account>)"` at
  watcher start (separate budget), make every query in the loop
  failure-safe (`2>/dev/null || echo pending`, `pending` = keep waiting),
  and never let one jq feed both the nonterminal and the failure verdict.
  On a 403, read `gh api rate_limit` for the reset instead of guessing.

- **Fetch the issue node id for THIS unit — never reuse one from the last.**
  The `addCloseIssueReferences` mutation takes an opaque `I_…` node id, and
  a node id carried over from a previous unit links the new PR to the old
  issue: the write succeeds, the body still reads `Refs #N` for the right
  one, and nothing errors. Resolve the node id by `issue(number:N)` in the
  same call that writes, and verify through the PR's
  `closingIssuesReferences`.

- **`clientMutationId: null` is the success payload, not a no-op.** The
  link/unlink mutations return nothing else; a `--jq '.data…clientMutationId //
  .errors[0].message'` filter prints a blank line on success and on silence
  alike. Read the raw response once when a mutation prints nothing, then
  verify the edge — never retry the mutation on a blank line.

- **The issue's `CONNECTED_EVENT` timeline is append-only history.** After a
  wrong link is removed it still lists the PR; that is a log, not the live
  edge. Only the PR's `closingIssuesReferences` is the live state.

- **Keep the edited config/code comment-free.** The operator strips
  explanatory comments from merged manifests/configs (repeated
  correction); put the rationale in the PR body and commit body instead,
  and make the cleanup diff pure deletions when removing them after the
  fact.

- **A branch delete that 403s on the GitHub secondary rate limit is
  deferred work, not a retry loop** — immediate retries deepen the limit
  (the merge itself usually still succeeds); schedule a one-shot cron
  carrying the HTTPS_PROXY requirement + the
  `gh api -X DELETE .../git/refs/heads/<branch>` command, deliver
  locally, and verify removal next session.

- **A user-pushed branch may be invisible to local clones**: fleet clones
  use a main-only fetch refspec, so `git fetch origin` never shows
  feature branches and an empty `git log origin/main..origin/<branch>`
  proves nothing. Locate the repo with
  `gh api repos/<org>/<repo>/branches --jq '.[].name' | grep <branch>`
  per candidate repo, then `git fetch origin <branch>` and work off
  `FETCH_HEAD`.

- **`gh pr merge` failure text sits at the TOP of the output** — the
  GraphQL error precedes the trailing `Learn about ...` help hints, so a
  tail-truncated read shows only boilerplate while the merge silently
  did not happen (exit code 0 does not prove landing). Read with `head`,
  and confirm every merge with a follow-up
  `gh pr view --json state,mergeCommit`.

## Repo-specific notes

Read `references/cloud-pi-native.md` when opening a PR in a
cloud-pi-native repo (origin-only pushes, French title/body, `Refs` block).

Read `references/landing-protections.md` when a merge is blocked on
`machines`, `knix`, `manifests`, or `websites`: code-owner/self-approval
rules, last-push approval, review-thread resolution, unattributed-change
blocking, the two-identity landing dance, and
required-checks-vs-runner-queue diagnosis.

## See also

- `sks-edit` SKILL.md (prose rules) · `sks-commit`
  (parity rule) · `sks-issue-refine` (converged issue) ·
  `sks-async` (stacked PRs) · `sks-pr-triage` (metadata).

## Execution ledger

Track the work in the harness todo toolset (`todo_list`): one entry per
work item (gate, review round, investigation phase, issue, or hypothesis
check; one plain entry for a single short action), marked complete only
when the item's gate has passed and the read-back confirms it, and marked
skipped with a reason when the item does not apply — the todo list is the
execution record; status prose only reports outcomes.
