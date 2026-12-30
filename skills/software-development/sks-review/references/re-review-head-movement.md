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
(`gh pr view <N> --json state,mergedAt,mergeCommit`). A merged or closed PR
ends the review there with a one-line result. Only when the request asks for a
post-merge review, do one — re-fetch the live head, grade findings against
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

## Rebased head: `range-diff`, not `patch-id`

A rebase onto a newer main changes the context of the hunks, so
`git patch-id --stable` can differ when the author changed nothing. Compare
the two versions of the whole PR, commit by commit:

```bash
git range-diff \
  "$(git merge-base origin/main <old-sha>)..<old-sha>" \
  "$(git merge-base origin/main <new-sha>)..<new-sha>"
```

`=` marks an unchanged commit. For `!`, read the inner diff: when only context
lines moved, the author changed nothing. `<` and `>` mark a commit that was
dropped, added or rewritten. Review every real difference, name both shas, and
report it: the PR body rarely mentions an amend hidden in a rebase. An error
such as `bad revision` means a head was not fetched, not that nothing changed.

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

## Auto-dismiss did not fire: dismiss the stale review yourself

Pushing a new head is supposed to auto-dismiss a stale
`CHANGES_REQUESTED` review (the repo's "dismiss stale pull request
reviews" setting), but it sometimes does not happen — the setting is
off, or a GitHub incident leaves the review stuck while the web UI
cannot reach it. A review pinned to a superseded head then blocks the
PR forever. When re-reviewing at a moved head, list the live reviews —
all pages — and dismiss your own stale ones:

```bash
you=$(gh api user --jq .login)
head=$(gh api repos/<org>/<repo>/pulls/<N> --jq .head.sha)
gh api --paginate repos/<org>/<repo>/pulls/<N>/reviews --jq '.[]' \
  | jq -r --arg you "$you" --arg head "$head" \
      'select(.state=="CHANGES_REQUESTED" and .commit_id != $head)
       | [.id, .commit_id, .user.login] | @tsv' \
  | while IFS=$'\t' read -r id commit author; do
      head=$(gh api repos/<org>/<repo>/pulls/<N> --jq .head.sha)
      [ "$commit" = "$head" ] && continue   # live head: never dismiss
      if [ "$author" != "$you" ]; then
        echo "report to operator, not dismissed: review $id by $author"
        continue
      fi
      gh api -X PUT repos/<org>/<repo>/pulls/<N>/reviews/$id/dismissals \
        -f event=DISMISS \
        -f message="Stale review on superseded head $commit."
      gh api repos/<org>/<repo>/pulls/<N>/reviews/$id --jq .state
    done
```

Rules: dismiss only reviews you authored (`user.login == $you`) — a
human reviewer's stale `CHANGES_REQUESTED` is a human gate, not yours
to dismiss; the loop prints those for the operator to decide instead.
Re-read the head before each dismissal and skip a review pinned to
that fresh head: a live `CHANGES_REQUESTED` on the current head gates
the merge until re-reviewed; never dismiss it. Verify by read-back
per review id — `GET .../reviews/<id>` must print `DISMISSED` — not
by the mutation return, and not by `reviewDecision`, which still reads
`CHANGES_REQUESTED` while any live review remains on the head.
