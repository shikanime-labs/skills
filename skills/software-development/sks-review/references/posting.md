# Review Posting

Posting mechanics for the `## Posting (PRs)` section of
`references/pr.md`.
Load before posting a PR review.

## Payload and head pin

The full review payload (`event`, `body`, `comments[]`) goes through
`scripts/post_review.py` on a file written with the file-write tool. `gh api`
with `-f`/`-F` would stringify arrays, and the API 422s `"..." is not an
array`. Pin `commit_id` to the head sha re-fetched immediately before posting
(`gh api repos/<org>/<repo>/pulls/<N> --jq .head.sha`); a review pinned
to a superseded head lands on the old-commit view and reads as
unreviewed on the current files. Verify each inline anchor before
posting (`references/inline-comments.md`).

## Unattended posting

A Hermes run with nobody present refuses `gh api` writes, so post with
`scripts/post_review.py`. It can post a review in our organizations and nothing
else. Never edit it, and never put another write in a script to get past a
refusal. When the post fails, keep the payload, block the card and say the
review was not posted. Never report such a review as done.

## Re-fired review requests

Before posting anything on a re-fired review request, compare the current
head sha against the head your last review covered — same head is NOT a
new review: re-verify the prior findings against the live branch, report
status in chat, post nothing
(`references/re-review-head-movement.md`).

## Look-back corroboration

Look back before posting: bot reviews (CodeRabbit) often already flag the
same bug — cite their agreement as corroboration in your own finding,
never skip the finding because a bot made it.

## Requested-review verdict

When the commit author is the same human who asked for the review (the
agent identity only opened the PR), post the verdict as `COMMENT` with
the verified-gates summary instead of `APPROVE` — the comment is the
audit record and CODEOWNERS still owes the core approval; an approve
from the opening account is noise, not signal.

## Live human review cycle

When the PR already carries a human reviewer's active `CHANGES_REQUESTED` at
the current head — unresolved threads naming concrete defects — a second
reviewer's job is verification, not verdict: re-check the open findings
against the actual source (the chart template, the test guard, the config
the finding cites), hunt for misses, and post ONLY when there is signal to
add — a miss, a correction to a finding, or corroboration that changes the
outcome. When the open findings stand and no miss is found, post nothing: an
echo-review of a live human cycle is noise. Report the verification in the
session block, mark the notification thread read, and move on — a
review-request notification is not an obligation to post.

## Bot-authored PRs

When the PR author is a bot that will not act on review feedback
(Renovate, Dependabot, agent-generated PRs), review comments alone are a
dead end — hand the PR to `sks-land` when findings are non-blocking, or to
`sks-pr` / `sks-commit` when a fix is needed. The reviewer stays report-only;
a human approves.

## Transient faults on review POST

`references/execution-pitfalls.md` owns the stuck-PENDING recovery — a failed
POST can leave an empty PENDING review that blocks later posts; delete it and
repost. On top of that:

A POST whose response dies in a connection-flake window proves nothing — the
review may have landed anyway. Never blind-retry the POST: read back
`pulls/<N>/reviews` first, and inside a retry loop re-check the review count
before every attempt, POSTing only while it is still zero.

- A 502 or bare `unexpected end of JSON input`, empty body, is a transient
  GitHub fault, not a payload problem — diagnose with `--include` to see the
  real status, retry after 30–60s backoff. A later retry flipping to 422 is
  the real blocker — treat it per its own cause.
- `error connecting to api.github.com` is a local DNS flake: the request never
  reached GitHub, no PENDING is left, retry is safe. Wrap reads in a bounded
  retry loop gated on non-empty output; when a POST keeps failing, route
  through the local proxy if one is up, confirm with a proxied `curl -m 5`
  first.
- A 422 on the review POST usually means the head moved mid-review and the
  anchors are stale: re-pull the diff, re-resolve every line against the new
  head, re-pin `commit_id`, repost.
- "lock prevents review" 422 means the repo is archived or the issue is
  locked — confirm both flags, `gh api repos/<org>/<repo> -q .archived` and
  `.../issues/<N> -q .locked`, and fail fast: deliver findings in the session
  report, no retry variants.

## Live schema is ground truth

Before posting a finding that relies on an API/GraphQL shape claimed in the
diff or PR body, introspect it live — `gh api graphql -f query='{ __type(name:
"<InputType>") { inputFields { name } } }'` — skill bodies and issue text go
stale; the live schema does not.
