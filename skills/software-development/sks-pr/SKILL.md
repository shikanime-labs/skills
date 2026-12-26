---
name: sks-pr
description: >-
  Use when opening a PR in a target-org repo or taking its draft to ready for human review: push to origin, bare --head, issue linkage, isolation gate, opens as a draft, ready gate.
version: 0.7.0
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-commit
      - sks-converge
      - sks-edit
      - sks-issue
      - sks-issue-refine
      - sks-review
      - sks-sudo
      - sks-triage
  hermes:
    tags:
      - github
      - pull-requests
      - review
    related_skills:
      - sks-commit
      - sks-sudo
      - sks-converge
      - sks-land
      - sks-harness
      - sks-autopilot
      - sks-edit
      - sks-issue
      - sks-issue-refine
      - sks-plan
      - sks-review
      - sks-triage
platforms:
  - linux
  - macos
  - windows
---

# PR Creation

Open PRs against the org repos (scope per `sks-harness` `references/shikanime.md`):
push to `origin`, open with `--head <branch>` (bare — add `<org>:` only for
a fork branch), base `main`, plain-English (or `doc:`) title, issue linkage.
Repo enforcement (branch protection, CI, hooks) is detected per repo.

Automation runs start in `sks-autopilot`, whose auto-pr policy gates
opening a PR when no operator prompted the work and loads this skill.

## Plan lookup

Before working an item, follow `sks-task` `references/plan-lookup.md`: read the
plan record on the item, keep its dates, and route an unplanned item back to
`sks-plan`.

## When to Use

- "Open a PR in a target-org repo."
- "Ensure issue linkage before creating a PR."
- "Push to origin and land through the plain pull-request path" (stacking
  and landing recipes in `references/pr-landing.md`).
- The trigger is the act of opening a PR in an org repo, not being asked
  to "open a PR": when a fix session ends with a push, run this whole
  procedure unprompted — template-probed body, draft state, isolation
  gate, duplicate check, triage. Retrofitting the gates after the fact (body
  rewritten to the template late, triage deferred, no draft state) reads
  as an unmanaged PR and costs an extra edit round per gate.

## Gate: no verification-only PRs

Never open a PR whose only payload is a probe — an inert value flip, a
test annotation, a canary change — to watch automation (CI, Flux GC,
webhooks) react. Prove runtime behavior with live cluster/API reads plus
local render evidence instead, then delete the branch without landing
anything. A PR must change the repo's intended steady state; if the
mechanism already exists in-repo, the change is nothing, and "nothing"
lands as nothing. Close such a branch the same turn, the reason as its
closing comment and the branch deleted (the close command lives in
`references/github.md`), and record the live-read evidence on the owning
issue instead of a merge.

## Internal policy: push to origin

All PRs open from `origin` (the cloned org repo). Push the branch to `origin`
and open with the bare `--head <branch>`: `<org>:<branch>` is a fork
cross-reference that fails on a branch that already lives in the base repo (the
failure text is in `references/github.md`). Use the `<org>:` prefix only when
the branch lives in a fork. Where the local clone path and the gh remote
disagree on owner spelling (see `sks-harness` `references/shikanime.md`), trust
the gh remote as canonical.

## Prerequisites

- Authenticated to the org on the forge CLI; the active identity is a
  collaborator with push right. Do NOT switch identity here; push to
  `origin` directly — `sks-sudo` owns identity switches when one is genuinely
  required.
- Linked issue exists and is triaged (entry gates owned by `sks-issue`, then
  `sks-triage`; an untriaged issue routes there before this skill
  proceeds); verify it matches the change
  (`git blame` / `git show <commit>` if unsure).
- Branch pushed to `origin` before opening.

Deep detail (squash/author/sign a finalized commit, content verification, and
the full pitfalls list) lives in `references/squash.md` — load it before
squashing or when diagnosing a squash/force-push/rebase failure.

## Org PR conventions

Title parity with the commit subject, body headings, reviewer
fill-empty, draft policy, and repo-class adaptation (semantic-release,
templates, queue-enforced repos) are tabulated in
`sks-edit` `references/pr-conventions.md` - read before authoring the PR body;
the repo's own conventions win where they diverge. No template at either
location: use the fallback shape from
`sks-edit` (`references/github-text.md`, Fallback Body Shapes).

## Procedure

### 1. Branch + commit

- Feature branch off `main` (e.g. `fix/rwx-nfs-v4.0`). `main` is protected on
  some repos (see `sks-harness` `references/shikanime.md`) — never commit
  directly to `main`.
- Cut every branch from a freshly fetched `origin/main`: `git fetch origin
  && git checkout -b <branch> origin/main`. Never reset the current checkout
  to get there; that discards uncommitted work. A branch cut from stale
  local main ships an already-merged older commit into the PR
  as dangling baggage.
- Commits per `sks-commit` (plain English / `doc:`; repo hook policy wins).

### 2. Rebase onto `main` + isolation gate (MANDATORY before any push)

Every PR carries ONLY its own change set. Before pushing, verify both:

1. Isolation — the change set is exactly the intended files, no
   foreign/dangling files from parallel agents or interrupted sessions.
   - Scope gate: `git diff --stat origin/main..HEAD` is the gate;
     `git ls-files` prints the WHOLE tree, not the change set, so filtering
     it yields every file and a false positive. Scope = the diff stat,
     nothing else.
   - Dirty check: `git status --porcelain --untracked-files=all` plus
     `git diff --stat origin/main..HEAD`. Orphan commits from other
     sessions that sit on no remote branch must not ride the PR: branch
     from `origin/main` and build there, never on top of an unpushed
     sibling.
2. Conflict-free base — the branch descends from the PR base with no
   conflict markers.

```bash
git rebase origin/main
```

- Conflict or `<<<<<<<` markers: STOP. Resolve (keep `main`'s additions AND the
  fix), then `git add` and `git rebase --continue`. Never push conflict markers.
  Remote cross-check: a conflicting or dirty merge state is a real conflict;
  a blocked state is pending CI, not conflict (the merge-state read and its
  values live in `references/github.md`).
- `git rebase` rewrites commits and drops signatures — re-sign with
  `git commit -S --amend --no-edit` or `git config commit.gpgsign` before
  pushing (see `sks-dev`).
- Any rewrite of an already-pushed commit (rebase, `git commit --amend`,
  squash) is not a fast-forward: a plain push is rejected and the PR head
  stays stale until the lease push lands. Read `references/git-push.md`
  before force-pushing a rewritten branch: the lease push, the stale-head
  read-back, the same-sha guard, and the stop for a head another session
  has moved.
- A correction that reverses a design rests on a premise: test the premise
  before undoing the work, and report the evidence with the revert either
  way. `sks-investigate` owns hypothesis testing; probe recipes are in
  `sks-issue-refine` `references/premise-probes.md`.

### 2b. Duplicate / stack check (MANDATORY before opening the PR)

Run BOTH PR-template probes before writing any body (drafting before the
probe returns is the miss), not after the first push — the repo-local probe
alone misses an org-level template, and a PR opened in the fallback shape
has to be reshaped after the fact. Both probes — the repo's `.github/`
directory and the org `.github` repo — live in `references/github.md`.

When an org template is present its headings win verbatim, even when recent
merged PRs in that repo used a different shape (they predate it or skipped
it). When a template exists, reshape the body from the file before
reporting done (the edit command lives in `references/github.md`).

Same bar as `sks-issue` step 0, on the PR side. Search open AND recently-closed
(~30d) PRs by title similarity before opening ANY new PR; halt on a
duplicate title — the title-keyword search and the open-PR list with head
branches live in `references/github.md`.

- Duplicate (halt) — an open PR with a near-identical title already
  delivers this change (same files/intent): HALT, report the `#N`, do NOT
  open a second PR. Push your revision onto that PR's branch or comment
  instead. A recently-closed PR with an identical title+body means the work
  already shipped or was rejected — halt and surface it to the operator;
  never silently re-open it.
- **Stack required** — an open PR touches the same area and your change depends
  on it (or conflicts without it): base your branch ON that PR's head branch,
  not `main`. Open yours with that branch as the base (re-base to `main`
  after theirs lands). Record both PR URLs in `## References`.
- **Neither** — proceed with `main` as the base.

### 2c. Push to origin + open PR

```bash
ORG=<org>
git remote add origin "git@github.com:$ORG/<repo>.git" 2>/dev/null || true
git push -u origin <branch>
```

Then open the PR with the create command in `references/github.md` — repo,
base `main`, the bare head, plain-English title, body from the probed
template or the fallback shape from `sks-edit`. Always pass the head
explicitly: on a brand-new branch gh cannot infer it and aborts right after
a successful push — name the head instead of re-pushing (the failure text
is in the same file). The issue link is Development metadata added at
triage, not a body line.

`sks-harness` ships `scripts/push.py`, which runs this sequence for a git
worktree under the `gh` account that `--push-as` names.

PRs assign no reviewer at opening: the repo's CODEOWNERS auto-requests
the owners. Only `sks-triage` requests a reviewer, and only when the
PR carries none (`sks-harness` `references/shikanime.md`).

Open every PR as a draft at creation. The promotion gate train is in
`references/ready-gate.md`; never flip the draft without it. A draft is a holding
state, not a park: in repos whose CI workflow skips draft PRs (the skills
repo's `Integration` workflow — its checks read prints nothing for a
skipped draft) a parked draft can never satisfy the green gate; take it to
ready as soon as the change itself is complete, and hold
the PR in draft only while the change is still incomplete.

### 2d. Verify mergeable after submit

The merge must read mergeable on the remote: a conflicting state means the
rebase didn't take, a behind state means `main` advanced (rebase again) —
the read and its values are in `references/github.md`.

The mergeable verdict is computed lazily — a fresh `git rebase
origin/main` + re-push forces the recompute. Don't declare done on a stale
conflicting verdict.

After the push, the PR's commit list (same file) must list EXACTLY the
intended commit(s) before the PR is flipped to ready — a foreign commit in
the list means rebase the branch, not merge-and-apologize.

Read the pushed commit's signature through the API, not locally — it must
read verified (`true`). Verify the remote head equals the local branch head
the same way (both reads live in `references/github.md`), and grep
the CI log for warnings the green check still carries — a passing `test`
step can emit a
drift or deprecation warning that the pass/fail column hides.

### 2e. On revision (PR already open): reconcile review threads

New commits void prior review. Before done: (1) load `sks-converge`, drive
every thread to resolved — address pertinent in diff, discard non-pertinent with
a one-line comment, never silently; (2) re-run `sks-review` if logic changed;
(3) verify the issue's DoD ledger is still N-of-N against the new head.

### 3. Apply triage metadata

Run `sks-triage` (#N) as part of the same pass, not a follow-up turn:
the agent opening the PR is also the triager, a PR posted and reported
done before triage is the failure the operator corrects, and a later
triage turn may never fire. It sets every empty determinable field
(labels, assignee, milestone, project,
reviewers). Rules live in `sks-triage`; don't re-derive here. Labels
can ride creation — assignee, milestone, project, reviewers exist only
after this step. A labels-only PR is the known miss, not a triaged one;
the verification read-back must cover every class or triage did not
happen. NEVER FORGET to self-triage.

### 3b. Development link (the sidebar edge, not the body line)

`Refs #N` in the body is a textual cross-reference; the Development
sidebar is a separate link edge — the closing-issue link mutation, with
the issue node id resolved for THIS unit in the same call that writes.
The read-back is the PR's closing-issues references — it must print the
intended issue and nothing else; remove a wrong edge with the matching
unlink mutation, the same shape. The mutations and the read-back live in
`references/github.md`; recipe: `sks-triage` `references/pr-scope.md`.

### 4. Take the draft to ready

When CI is green and the PR should go to human review, read
`references/ready-gate.md` and run its gates in order: head pinned, body
reconciled with the diff, checks green, first review done, triage complete,
mergeable, then the flip. The first failure stops the flip, and any push
restarts the gates. The gate never merges; landing is `sks-land`.

## Post-steps

- **Protected `main`** (`sks-harness` `references/shikanime.md`): a
  separate approving review may be mandatory; don't self-merge if blocked.
- **Merging**: `sks-land` owns the merge recipes and gates — read it before any
  merge. The self-approval-blocked default (operator `lgtm` authorizes an
  APPROVED review from the non-author account; merge pinned to the head commit,
  never with an empty body — the required trailer goes in the merge body) lives
  in `references/pr-landing.md` and `sks-harness` `references/shikanime.md`.
  Other repos: merge per allowed strategy once green + reviewed.
- **CODEOWNERS-gated repos** (`machines`, `knix`): agent merges are
  blocked from every direction and the admin bypass does NOT lift it — read
  `references/landing-protections.md` before attempting any merge
  variant, and surface the approve link instead of retrying variants.
- **Direct landing**: user authorizing "push to main" / "land it" overrides the
  PR path — push directly, don't open a PR.
- **Docs follow-up**: if this PR changes user-facing behavior or adds a feature,
  plan a `sks-doc` update after merge: write the canonical detail in the repo's
  `docs/`, then update the wiki index to link it.

## Verification

Read the PR back — title, base, body, labels, assignees, milestone, project
items and review requests (the read is in `references/github.md`). Confirm
base is `main` (or repo default), title is plain-English/`doc:`, body links
the correct issue, and the mergeable verdict is positive (step 2d). Step 3
read-back covers every class — labels non-empty, assignee per
`sks-triage`, reviewer requested when CODEOWNERS left none, board
card when one exists, milestone null only as a seen decision. A PR
failing any class is untriaged — run `sks-triage` before reporting done.

## Pitfalls

- **Step 2b missed a re-issue of the same unit.** Two PRs were opened with
  byte-identical title and body; the duplicate was closed after a full CI
  churn — merged in shikanime-labs/skills #589, its twin closed as #584.
  An open-only enumeration does not catch it: a near-identical title against
  an open PR, or an identical title+body against a recently-closed one, is a
  halt, not a second PR.

- **`nix build` in the repo root drops a `result` symlink into the
  working tree.** It is untracked, so a broad `git add -A` ships it even
  though the isolation gate ran earlier, and one diagnostic build turns a
  scoped 4-file PR into a 5-file merge. Rule: run `nix build`/`nix flake
  check` with output out of the working tree, or re-run the isolation gate
  (`git diff --stat origin/main..HEAD` plus
  `git status --porcelain --untracked-files=all`, step 2) after any build
  command and before the final push — `rm result` when it appears. Never
  absorb it with a `.gitignore` line inside the same PR: an unrelated
  ignore rule breaks isolation the same way the symlink did.

- **Fetch the issue node id for THIS unit — never reuse one from the last.**
  The link mutation takes an opaque node id, and a node id carried over
  from a previous unit links the new PR to the old issue: the write
  succeeds, the body still reads `Refs #N` for the right one, and nothing
  errors. Resolve the node id by issue number in the same call that
  writes, and verify through the PR's closing-issues references (the
  mutation shape is in `references/github.md`).

- **A `null` mutation receipt is the success payload, not a no-op.** The
  link/unlink mutations return nothing else; the response filter prints a
  blank line on success and on silence alike (the filter lives in
  `references/github.md`). Read the raw response once when a
  mutation prints nothing, then verify the edge — never retry the mutation
  on a blank line.

- **A file-valued API write can post the PATH, not the file.** Only the
  field flag expands `@<path>`; the raw-field flag takes the string
  literally, so the call exits 0 and the comment or body lands as one line
  of filesystem path — the flags and the safe body-file forms live in
  `references/github.md`. Read the posted body back and compare its byte
  count to the source file before reporting the write — an exit 0 and a
  returned comment id prove only that something was posted.

- **The issue's connected-events timeline is append-only history.** After a
  wrong link is removed it still lists the PR; that is a log, not the live
  edge. Only the PR's closing-issues references is the live state (the
  event name is in `references/github.md`).

- **Keep the edited config/code comment-free.** The operator strips
  explanatory comments from merged manifests/configs (repeated
  correction); put the rationale in the PR body and commit body instead,
  and make the cleanup diff pure deletions when removing them after the
  fact.

- **A user-pushed branch may be invisible to local clones**: fleet clones
  use a main-only fetch refspec, so `git fetch origin` never shows
  feature branches and an empty `git log origin/main..origin/<branch>`
  proves nothing. Locate the repo with the branch-list read in
  `references/github.md`, filtered to the branch, per candidate
  repo, then `git fetch origin <branch>` and work off `FETCH_HEAD`.

## Repo-specific notes

Read `references/merge-pitfalls.md` when a merge attempt fails: the
dismissed-approval, draft-refusal, watcher rate-limit, branch-delete 403,
and merge-failure-text pitfalls.

Read `references/cloud-pi-native.md` when opening a PR in a
cloud-pi-native repo (origin-only pushes, French title/body, `Refs` block).

Read `references/landing-protections.md` when a merge is blocked on
`machines`, `knix`, `manifests`, or `websites`: code-owner/self-approval
rules, last-push approval, review-thread resolution, unattributed-change
blocking, the two-identity landing dance, and
required-checks-vs-runner-queue diagnosis.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `references/github.md` — the GitHub plane (template probes, duplicate
  search, create, merge-state and signature reads, Development link,
  verification read-back); the body names the load condition at each step.
- `sks-edit` `references/github-text.md` (prose rules) · `sks-commit`
  (parity rule) · `sks-issue-refine` (converged issue) ·
  `sks-task` (stacked PRs) · `sks-triage` (metadata).

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-task` for the ledger toolset of the harness in use.
