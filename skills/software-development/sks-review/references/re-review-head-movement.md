# Re-Review Requests and Head Movement

Deciding whether a re-requested review needs work: attribute the PR first,
then compare the notification head sha against what was already reviewed —
unchanged heads are duplicates, moved heads re-verify from the new diff.

## Attribute the PR first

Read the commit author (`gh api
repos/<org>/<repo>/commits/<head-sha> --jq
'.commit.author.name, .commit.author.email'`), not the opening account —
the operator identity opens PRs on behalf of humans, so "opened by the
agent" does not mean "authored by the agent"; cross-check session history
before claiming or denying authorship in chat.

## Already-merged PRs

Before scoping ANY review request, read `state`/`mergedAt`
(`gh pr view <N> --json state,mergedAt,mergeCommit`): an already-merged PR
is a post-merge review — re-fetch the live head, grade findings against
merged main (a defect that landed is a follow-up finding for the author to
fix forward, never a merge gate), and post `event=COMMENT` noting it is
post-merge. Also diff the PR head against the merge commit — a non-empty
diff means main moved past the PR and later commits belong to someone
else; never attribute them to the PR. Pin a post-merge review's `commit_id` to the
PR head
sha, not the squash-merge commit on main — the inline anchors do not exist
there; locate the merge commit via `compare/<head-sha>...main` and name it in
the body. Before flagging anything, scan trunk history for the touched files
— a follow-up commit may already have landed the fix; cite that commit instead
of re-flagging it.

## Same head = NOT a new review

The webhook re-fires review requests on PRs you already reviewed. Before
posting anything, compare the current head sha
(`gh api repos/<org>/<repo>/pulls/<N> --jq .head.sha`) against the head
your own last review covered:

```bash
gh api repos/<org>/<repo>/pulls/<N>/reviews \
  --jq '[.[] | select(.user.login=="yorha-operator") | {state, commit_id}]'
```

Same head = NOT a new review: re-verify the prior findings still hold
against the live branch (fresh clone, re-run the probes), report status in
chat, and post nothing — a second review on one head violates the
one-review-per-head rule and buries the open findings under duplicates.

## The head can move WHILE the review runs

The author may amend or force-push mid-pass — the sha fetched at step 1 is
already stale by posting time. Re-fetch the head sha immediately before
posting and pin `commit_id` to that value; a review pinned to a
superseded head lands on the old-commit view and reads as unreviewed on
the current files.

Isolate what the fix commit actually changed with
`gh api repos/<org>/<repo>/compare/<old-head>...<new-head>` — THREE-dot
only: the two-dot `..` form 404s "Not Found" between amended commits
because they share no direct lineage. Re-verify each previously-flagged
finding against its target file at the NEW head (read the file, don't
trust the compare patch alone) before softening the verdict.

When every finding is resolved at the new head, post a body-only COMMENT
review (no inline comments) whose body lists what was re-verified — the
new head earns its own review record and the body is the audit trail for
the verdict change.
