---
name: sks-pr-resolve
description:
  Use when resolving a PR's review conversations (incl. CodeRabbit),
  checking the DoD ledger, converging red required checks, and
  reconciling merge conflicts before merge — never merging itself.
version: 0.4.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - github
      - pull-requests
      - review-threads
      - reconcile
    related_skills:
      - sks-review
      - sks-pr
      - sks-land
      - sks-issue
      - sks-investigate
      - sks-converge
      - sks-context
platforms:
  - linux
  - macos
  - windows
---

# PR Resolution

Reconcile a PR: enumerate review
conversations, check the linked issue DoD ledger, report approval/CI. **Never
lands the PR** — that is `sks-land`.

For org-specific conventions (repo scope, self-approval quirks, merge-queue
workflow ids), read `references/shikanime.md` when operating in a shikanime
org.

## When to Use

- "Resolve the suggestions on PR #M", "clear the review threads on #M".
- "The PR's required check went red — converge it" — Gate 3 drives the
  head back to green.
- "Handle the CodeRabbit comments on #M" — evaluate the bot's proposed
  fixes and reconcile its threads.
- "Is PR #M ready to land?" — reconcile and report, no merge.
- Pre-landing cleanup before handing off to `sks-land`.
- "Resolve review threads on an org PR."
- "Check if a PR is ready to land (reconcile + report)."

Not for opening (`sks-pr`), reviewing (`sks-review`), merging (`sks-land`).

## Gates

### Gate 1 — Branch resolvable

If the PR conflicts with its base (`gh pr view <M> --json mergeable` =
`CONFLICTING`), resolve first: load `sks-converge`, restack the PR branch onto
the moved base, keep both sides' intent, and re-push. Re-run this gate until
`mergeable` = `MERGEABLE` before reconciling threads — a conflicted diff makes
every downstream check ambiguous.

### Gate 2 — DoD ledger

Criteria = the `- [ ]` tasklist in the linked issue body (see `sks-issue`);
verify each against diff/CI.

```bash
gh issue view <N> --repo <org>/<repo> --json body --jq .body  # read tasklist
gh pr view <M> --repo <org>/<repo> --json body,state --jq .body
```

- Unchecked box ≠ done — report it, never silently mark done.
- If met, check the box (`gh issue edit` or API) with evidence in a comment
  first.
- A criterion citing a literal `git grep` command goes stale when the PR
  refactors the symbol into another file — verify the criterion's
  **intent** against the tests/diff and report the literal as superseded,
  never failed on the stale grep alone.
- No linked issue → stop: link one (`sks-issue`) or get explicit ledger-free
  confirmation.
- **No merge here** — this gate only reports; `sks-land` acts.

### Gate 3 — Approval + CI (converge CI, report approval)

`sks-review` must have run on the final head commit and approved. Re-review
if new commits landed after the last review. Check approval via the query in
`references/resolve.md`.

After resolving threads or pushing a fix, re-request the reviewer: remove
then re-add with `gh pr edit`, then re-verify approval on the new head.
A remove+add cycle emits a new review request (and a new reviewer
notification); a request that is already pending notifies nobody — an
operator's "re-ask review" means running the remove+add cycle again, not
checking that the request exists (`requested_reviewers` listing the
reviewer is the silent case, not the ask). Read the request back via REST
(`gh api repos/$R/pulls/$N/requested_reviewers
--jq '.users[].login, .teams[].slug'`) — the GraphQL `reviewRequests` field
breaks on team spreads, and the REST payload is `{users:[], teams:[]}`, not
a bare list.
Resolving threads alone does not clear `CHANGES_REQUESTED` — that state comes
from submitted reviews, not thread state. Org approver and command live in
`references/shikanime.md` and `sks-land`.

- Where branch protection blocks self-approval, a verbal `lgtm` from the
  user satisfies this gate (see `references/shikanime.md`) — merge
  stays in `sks-land` (`gh pr merge --squash --admin`).
- CI: `gh pr checks <M> --repo <org>/<repo>`. Exit codes: 0 = all pass,
  1 = failing (or no checks), 8 = pending. Non-required red checks do not
  block landing.
- **Red required check — converge, then re-run this gate** (same routing
  shape as Gate 1). Classify from the failing job's log
  (`gh run view <run> --job <job-id> --log`), never from the check name:
  - **Flake** (network hiccup, runner boot, download timeout) → one
    bounded re-run: `gh run rerun <run> --repo <org>/<repo> --failed`.
    A second identical failure is a real fault, not a flake — trace it.

  - **Code-caused** (the failure names your diff) → fix at the root cause
    in the PR workspace, `jj describe -m "<same subject>"` (re-signs,
    re-points the bookmark), re-push, re-review the new head.
    **`gh pr checks` verdicts apply to the merge commit, not your branch
    head** — compare the run's `headSha` against the PR's
    `merge_commit_sha` before reading a failure as branch-caused: a
    failing type/build check that passes on your head verbatim means base
    drift introduced the break in the merged tree (a main change widening
    a shared type back to optional is the recurring shape). Fix by
    restoring the guard for the union shape, not by re-deriving a
    local-only green. A lint check
    failing on commit metadata (e.g. commitlint `body-max-line-length`
    after enforcement recently landed on `main`) is code-caused history,
    not flake or infra: rewrap the offending commit bodies (`jj describe`
    re-signs and re-points the bookmark, or `git commit --amend`/rebase
    per body), re-push, re-query checks. No re-run helps; find the
    offenders first with:

    ```bash
    gh pr view <M> --repo <org>/<repo> --json commits \
      --jq '.commits[] | .messageBody' | awk 'length($0)>100 {print length($0)}'
    ```

  - **Pre-existing/infra** (fails on `main` too, or a non-200/403/
    action-syntax error untouched by your diff) → do not change PR code;
    surface as `BLOCKED: required check <name> — failing on main —
    <recovery>`.

  - **SonarQube/bot-reported findings on a passing gate** — a PR comment
    listing "N New Issues" under a **Quality Gate passed** badge is
    below-threshold noise: the check run that gates landing is green
    (verify `gh api repos/$R/commits/<head>/check-runs` for the Sonar
    check's `conclusion`), so do not fix, do not resolve threads over it,
    and do not delay the re-request. Only a failed gate changes the
    verdict. (The issues API itself is often auth-gated; the check-run
    conclusion is the evidence, not the issue list.)

  - A fix + re-push moves the head, which invalidates every earlier check
    run — re-query on the current `headRefOid`, never reuse a verdict.

### Gate 4 — Conversations reconciled (core)

Every inline review thread must be reconciled. Enumerate threads and resolve
them with the GraphQL in `references/resolve.md`.

**History cleanliness (pre-gate).** Verify the PR's commit history is clean
before reconciling: `gh pr view <M> --json commits` — every commit subject
passes `sks-commit` shape, no fixup/wip/rebase artifacts. Stacked PRs
legitimately carry multiple commits, but each must be **relevant** — a logical
unit of the PR's change, not stray WIP. Route history cleanup to `sks-commit`
/ `sks-split` before Gates 2–4 run; a dirty or incoherent history makes every
downstream verification ambiguous.

**Review snapshot first.** A submitted review is a snapshot of a past head,
not the current one. Before writing any fix, date-compare the review against
the branch's commits and verify every review point against the CURRENT head
tree — post-review commits often already deliver it (reply at PR level citing
the commit + tree evidence, re-request, done). Only points still open at the
head get new work; a review body is also a task list — mine every point in
it, threads are not the only carrier. Two more shapes recur:

- **The fix already lives on the branch** — verify the point in the head
  tree (grep the symbol, read the hunk) before writing anything. The
  review predates a fix commit; the reply cites the commit sha + the
  tree evidence ("the guard is in place at `<sha>`: `<code>` line"), then
  resolve. Writing a duplicate fix or an empty reply wastes a review
  round.
- **The point belongs to a sibling PR** — when the review asks for work
  owned by another open PR (a util that lives there, a companion doc PR
  in another repo), the deliverable is a reply citing the sibling PR and
  its commit sha. Do not re-implement the sibling's change inside this
  diff, and do not resolve as done until the citation is posted.

For each **unresolved** thread:

- **Pertinent + in ledger** — verify diff/CI addresses it; resolve, else flag
  (blocks `sks-land`).
- **Pertinent + not in ledger** — add to issue tasklist (Gate 2), resolve if
  diff already covers it.
- **Not pertinent** — post one comment with the rationale, then resolve. Never
  resolve silently.
- **No root cause** — a bug fix reconciles but states no cause (symptom patch);
  flag and route to `sks-investigate`; do not resolve as done.
- **Bot comment (`coderabbitai[bot]`)** — same buckets; the author never
  changes the bar. Verify the claim on the current head, evaluate the
  proposed fix (root cause, scope, convention fit) before adopting any of it,
  then resolve with evidence like any thread. Never bulk-resolve by author
  (`@coderabbitai resolve`); load `references/coderabbit.md` when the PR
  carries CodeRabbit review comments.

When closing a thread with a fix, cite the concrete evidence in the comment —
the exact `- old` → `+ new` diff lines or the command/CI output proving it, not
a prose summary. (See the family message invariants in `sks-dev`;
`references/example-comment.md` for a filled example.)

Outdated (`isOutdated`) uncontested threads may be resolved without code change;
note supersession in the comment.

Issue-level discussion and PR comments are **out of scope** — only inline review
threads gate via `isResolved`.

## Pre-check — manual merge queue (high-impact PRs)

For PRs whose landing triggers heavyweight e2e validation (wide impact:
schema, auth flows, syncs, critical product paths), run the org's merge-queue
workflow manually in the current jj workspace as a pre-check — not a real
merge, but e2e validation driven on the branch:

1. Work in the PR's jj workspace (no shared workspace).
2. Scope: consumers of the touched API (cross-imports) → run the queue from
   the workspace carrying the root commit; isolated PR → its own workspace.
3. Run the queue manually (dry-run / branch validation, no fast-forward):
   - PASS → annotate "e2e validated (manual merge queue)" and continue.
   - FAIL → block the landing, report the failure + logs; do not check boxes
     or resolve threads silently.

Workflow id and impact rules per org: `references/shikanime.md` /
`references/cloud-pi-native.md` as applicable.

## Output

Readiness verdict:

- Ledger: N of N satisfied, listing open items.
- Approval: `sks-review` approval on current head (or verbal `lgtm` per
  `references/shikanime.md`).
- Conversations: every thread resolved with one-line rationale, or list needing
  author decision.
- CI: green / pending / failing.
- Docs: flag ops/architecture changes for a post-land `sks-doc` update.

Then stop — merging is `sks-land`'s job.

## Pitfalls

- Resolving silently — discarded suggestions owe a one-line why.
- Trusting a checkbox without evidence — verify each criterion against the diff.
- Reconciling after new commits without re-review — approval is bound to a head
  commit. Re-request the reviewer (remove then re-add); resolving threads does
  not clear `CHANGES_REQUESTED`.
- Treating issue/PR comments as gate threads — only inline review threads gate.
- Bulk-resolving CodeRabbit threads or applying its suggested patch unread —
  evaluate each bot comment first (`references/coderabbit.md`).
- Trusting a green check run — runs attach to a head SHA; after a fix +
  re-push (or a `main` advance that ejects a queued PR), re-query on the
  current head, never reuse the verdict.
- Unbounded re-runs — one `--failed` re-run per failure; the second
  identical failure gets traced, not re-rolled.
- Merging from this skill — it only reconciles; defer to `sks-land`.
- Read `references/cloud-pi-native.md` for its org before any write there.
- Verifying a reviewer-request exists instead of re-asking — a pending
  request notifies nobody; the operator's re-ask is the remove+add cycle.
- Treating a review's mention of another PR as that review's scope — a
  point owned by a sibling PR (fix shipped there, doc lives in its own
  PR) is satisfied by citing the sibling PR's commit, not by new work in
  this diff.
- Porting into a dependent PR without guard parity — a migration that
  carries a base PR's rules must byte-match those rules at its own head
  (`diff <(git show <baseHead>:<file>) <(git show <head>:<file>)`); the
  base keeps moving after its review, so parity is checked per write,
  not once.
- Correcting a PR body whose claims outrun its diff — re-read the actual
  diff, then rewrite the body to match it and say so in the reply.
- Amend then verify the COMMIT TREE, not the working copy — `git show
  <sha>:<file> | grep` the exact fix lines and re-read the remote head
  sha after every push. A workspace snapshot layer (jj auto-snapshot on
  each command, stale caches) can silently drop uncommitted file edits,
  and force-pushes shipping a stale tree have shipped before: the tree
  read-back is the only evidence.
- Scope-of-work corrections pull PRs back to their stated scope — when a
  review thread says a feature belongs in another PR, revert the whole
  hunk chain (component changes AND the utils they import) to the base
  state, verify no other file still imports a removed util, then push.
  And stage every file edit (`git add -A`) before amending: an unstaged
  working-copy edit is not in the commit, and the push ships the stale
  tree.
- Reading `FETCH_HEAD:<path>` after fetching several branches in one
  workspace — FETCH_HEAD is the LAST fetched ref, silently a different
  tree. Verify `git rev-parse FETCH_HEAD` matches the expected PR head
  before any tree read, or pin each PR to a local branch and read through
  that ref.
- Proving "the migration keeps the guards" by narrative — diff the
  migrated file against the base branch's version
  (`diff <(git show <base>:<file>) <(git show <head>:<file>)`); identity,
  or a named and explained delta, is the evidence.
- Assuming a reviewer-requested doc belongs in the PR's repo — locate the
  repo that owns the guide first; when it lives in a separate docs repo
  the deliverable is a companion PR there, referenced from the code PR,
  not a doc file smuggled into the code diff.

## Verification

```bash
# readiness verdict re-checked: ledger N/N, approval present, threads resolved
gh pr view "$N" --repo "$R" --json reviewDecision,state
gh api repos/"$R"/pulls/"$N"/comments --jq '.[].isResolved' 2>/dev/null || true
gh pr checks "$N" --repo "$R"   # exit 0 — required checks green on the head
```

## See also

- `sks-converge` — the jj-side loop Gate 1 routes through.
- `sks-investigate` — root-cause research before any fix.

## Execution ledger

Track the work in the harness todo toolset (`todo_list`): one entry per
work item (gate, review round, investigation phase, issue, or hypothesis
check; one plain entry for a single short action), marked complete only
when the item's gate has passed and the read-back confirms it, and marked
skipped with a reason when the item does not apply — the todo list is the
execution record; status prose only reports outcomes.
