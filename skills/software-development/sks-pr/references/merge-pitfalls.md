# Merge Pitfalls

Read when a merge attempt fails, and after any push to a protected branch
that may have voided an approval: the five merge-time failure modes
`SKILL.md` keeps out of its body, each with its recovery. Merge recipes and
gates belong to `sks-land`; repo rulesets that veto every merge variant
are in `references/landing-protections.md`.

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
  retry-with-`--admin` reflex is wasted on a draft — `gh pr ready` first,
  then re-read CI, because the ready flip triggers the workflows that
  skip drafts and a green verdict must name the new run.

- **A CI-to-merge watcher loop can exhaust the shared login's REST budget
  and then read its own 403s as CI failures.** A check-run poll every 60s
  costs ~120 calls/hour against the same 5000/hour budget the session's
  writes share; when the cap hits mid-wait, the API error JSON flows into
  the guard and `jq 'select(.conclusion == "failure")'` coerces the error
  object truthy — the watcher aborts a green PR "with failures" that
  never ran. Export `GH_TOKEN="$(gh auth token --user <other-account>)"`
  at watcher start (separate budget), make every query in the loop
  failure-safe (`2>/dev/null || echo pending`, `pending` = keep waiting),
  and never let one jq feed both the nonterminal and the failure verdict.
  On a 403, read `gh api rate_limit` for the reset instead of guessing.

- **A branch delete that 403s on the GitHub secondary rate limit is
  deferred work, not a retry loop** — immediate retries deepen the limit
  (the merge itself usually still succeeds); schedule a one-shot cron
  carrying the HTTPS_PROXY requirement + the
  `gh api -X DELETE .../git/refs/heads/<branch>` command, deliver
  locally, and verify removal next session.

- **`gh pr merge` failure text sits at the TOP of the output** — the
  GraphQL error precedes the trailing `Learn about ...` help hints, so a
  tail-truncated read shows only boilerplate while the merge silently
  did not happen (exit code 0 does not prove landing). Read with `head`,
  and confirm every merge with a follow-up
  `gh pr view --json state,mergeCommit`.
