# Review Posting

Posting mechanics for the `## Posting (PRs)` section of `SKILL.md`.
Load before posting a PR review.

## Payload and head pin

The full review payload (`event`, `body`, `comments[]`) goes through
`gh api --input` on a file written with the file-write tool — `-f`/`-F`
stringify arrays and the API 422s `"..." is not an array`. Pin
`commit_id` to the head sha re-fetched immediately before posting
(`gh api repos/<org>/<repo>/pulls/<N> --jq .head.sha`); a review pinned
to a superseded head lands on the old-commit view and reads as
unreviewed on the current files. Verify each inline anchor before
posting (`references/inline-comments.md`).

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

## Bot-authored PRs

When the PR author is a bot that will not act on review feedback
(Renovate, Dependabot, agent-generated PRs), review comments alone are a
dead end — hand the PR to `sks-land` when findings are non-blocking, or to
`sks-pr` / `sks-commit` when a fix is needed. The reviewer stays report-only;
a human approves.
