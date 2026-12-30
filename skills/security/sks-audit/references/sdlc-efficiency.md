# SDLC efficiency

Process metrics over the orgs' issues and PRs. Census: `gh api
"search/issues?q=org:<org>+is:open+type:issue" --jq .total_count` and the
same with `type:pr`; intersect both counts with the non-archived repo
list, since the search API has no archived filter. Untriaged: open items
missing derivable metadata, computed against what each repo supports.
Latency: over merged PRs in the window, time to first review and time to
merge, with bot-authored PRs in a separate row. Residue: issues still open
whose linked PR already merged, read per PR from Development links.
Stalls: open PRs with `reviewDecision` CHANGES_REQUESTED or
REVIEW_REQUIRED, or `mergeStateStatus` BLOCKED or BEHIND, older than 7 days.
Stale branches: heads merged or behind the default branch older than 7
days. Record every number before drawing any conclusion, and re-measure
in-session — a previous run's numbers are the baseline, never the current
value. Completion check: census, untriaged,
latency, residue, stalls, and stale branches each carry a recorded value
per org, with the median reported beside any p90. Cross-check the residue
count per PR, never by repo-wide text search. Findings from this surface
are proposals: file issues only, no fastlane PR.

## SDLC Efficiency Surface

Metrics pass over the orgs' issues and PRs. Facts first, conclusions after;
the audit mutates nothing it measures.

## Sources

- Census — `gh api
  "search/issues?q=org:<org>+is:open+type:issue&per_page=1" --jq
  .total_count` (repeat with `type:pr`), intersected with the repo set from
  `gh repo list <org> --json nameWithOwner,isArchived,defaultBranchRef`
  after dropping `isArchived` and empty repos. The search API has no
  archived filter, so a raw org count includes archived repos.
- Untriaged — run `sks-triage`'s `scripts/scan-untriaged.py` per repo
  instead of re-deriving the gap classes; it computes missing metadata
  against what the repo actually supports.
- Latency — merged PRs in the window (default 30): time to first review and
  time to merge; bot-authored PRs (renovate, dependabot, org bot
  identities) stay in their own row or they bury the human signal.
- Residue — issues still open whose linked PR already merged: read each
  merged PR's Development links or timeline for the issue number.
- Stalls — open PRs with `reviewDecision` CHANGES_REQUESTED or
  REVIEW_REQUIRED, or `mergeStateStatus` BLOCKED or BEHIND, older than 7
  days; read per repo, since org ruleset endpoints 403 on free-plan orgs.
- Stale branches — heads fully merged or behind the default branch, older
  than 7 days, excluding protected and stack-role branches. Enumerate every
  non-archived repo in every org in scope; a count from one repo's
  listing is a floor, and the two-org split hides heads — `websites` and
  `hakurei` sit in `shikanime-studio`, not `shikanime-labs`, and 404 under
  the wrong owner. A head with no merge-base against the default branch
  (compare returns `No common ancestor`) has no defined behind count — list
  it as orphaned history, never drop it.

## Time to production

PR review and merge latency stops at merge. When production deployment
timestamps exist, add time-to-prod: verified production deployment time minus
the chosen change-start timestamp, with the same window, median/p90, and bot
separation. DORA change failure rate is failed production changes divided by
all production changes in that population. Failed-deployment recovery follows
the maintenance reliability-metrics contract. If no deployment source exists,
report "not measured"; never substitute merge time.

## Noise metrics

When alert or triage data exists, track false-positive rate, duplicate rate,
and recurrence rate. Deduplicate before filing; issue counts alone do not
prove noise.

## Gaps

A gap is a metric worse than its recorded baseline or above an absolute
threshold: untriaged above 0, residue above 0, median human review latency
above 7 days, stale branches above 0. Rank by leverage over effort; a
worsening metric outranks a bad absolute number that is improving. Sample
the last 10 merged PRs against the repo's PR template when conformance is a
standing question. A gap already tracked by an open issue is listed, never
re-filed — host cron records carry no continuity ledger, so the tracker's
open issues are the dedup surface.

## Report shape

Table: metric, previous, current, verdict per row; findings marked new or
tracked. A clean audit is a valid outcome — flat numbers and zero filed
issues.

## Pitfalls

- `search/issues` mixes PRs into every result: without `type:issue` or
  `type:pr` in the query, both counts are wrong.
- `closingIssuesReferences` misses issues linked through Development
  metadata without closing keywords — the residue count is a floor; say so.
- The search API rate-limits at 30 requests per minute authenticated: batch
  org-level searches before per-repo work.
- p90 over a small population is one outlier; report the median beside it
  or the number lies.
- Mutating during an audit contaminates the next baseline: label fixes
  belong to `sks-triage`, rewording to its
  `references/pr-scope.md`.
- A search-index PR read can lag a live close by minutes — read state from
  `gh pr view` before acting on any PR a search returned.
- Date arithmetic on the committer date must parse the full ISO string with
  the offset; stripping `Z` before `date -j -f` yields an empty epoch and a
  false zero count.
