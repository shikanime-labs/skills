# Notification Sweep

The unread-GitHub-notifications sweep, absorbed from the former
`sks-triage-notification` skill. The umbrella owns triage decisions;
this reference owns the notification queue: org scope, noise classes,
act rules, and the traps that zero a sweep.

Org-specific scope (org names, reply identity) live in
`references/shikanime.md`; read it when operating in a shikanime org.
Dated noise classes and known-red CI signatures live in
`references/known-noise.md` — match a thread against them before spending
a report bullet.

## When to Use

- "Sweep my GitHub notifications" / "what's unread across the orgs".
- A recurring inbox-zero pass for agent-operated org accounts — as a cron,
  run it DAILY at most (a daily pass only needs to catch time-sensitive
  pings: mentions, review requests, direct questions; triage/landing jobs
  cover the rest, so keep the report short).
- A backlog of unread threads after time away — same rules, bigger batch.



Sweep unread GitHub notifications for the orgs in scope: read the queue,
open only the threads whose reason demands detail, act on the answerable,
report the human-gated, mark processed threads read. Pure noise gets nothing.

Org-specific scope (org names, reply identity) live in
`references/shikanime.md`; read it when operating in a shikanime org.
Dated noise classes and known-red CI signatures live in
`references/known-noise.md` — match a thread against them before spending
a report bullet.

## When to Use

- "Sweep my GitHub notifications" / "what's unread across the orgs".
- A recurring inbox-zero pass for agent-operated org accounts — as a cron,
  run it DAILY at most (a daily pass only needs to catch time-sensitive
  pings: mentions, review requests, direct questions; triage/landing jobs
  cover the rest, so keep the report short).
- A backlog of unread threads after time away — same rules, bigger batch.

## Procedure

1. **List unread threads.** `gh api /notifications --paginate -H 'Accept:
   application/vnd.github+json'`. Record per thread: reason, subject title
   and type, repository, updated_at, subject url. Completion check: the API
   queue is fully walked (paginate to the end).

2. **Open selectively.** Fetch thread detail
   (`gh api <subject url>`) only when the reason demands it:
   review_requested, ci_activity, assign, author. Mention/subscription noise
   is skipped without a detail fetch.

3. **Dedup against the last sweep.** A thread already summarized by a
   previous run and unchanged since is skipped silently. Cross-check
   `updated_at` against the last run's coverage — under cron,
   `~/.hermes/cron/output/<job-id>/` holds prior reports; the newest file
   per job dir is the previous run.

4. **Act per item.** Clearly answerable question → reply as a comment via gh
   under the identity the scope grants — never approve or merge anything.
   Needs a human decision → one bullet in the report. Pure noise (renovate,
   bot echoes, auto-closes) → nothing.

5. **Mark processed threads read.** `PATCH /notifications/threads/<id>` for
   every thread the run handled. The same thread must never appear in two
   consecutive reports.

## Pitfalls

- **The thread read-state field is `unread`, NOT `read`.** There is no
  `read` field on a notification thread: `.read` yields `null` on both the
  thread GET and the `?all=true` listing, and null is falsy — a
  `.read`-based check silently mislabels every thread. Verify processed
  threads with `--jq '.unread'` → must be `false`; when sanity-checking
  scope with `?all=true`, filter on `not .unread`.
- **Zero notifications is a scope question, not an answer.** Prove the
  token sees every org in scope: `gh api
  "/notifications?all=true&per_page=50&sort=updated&direction=desc"
  --paginate` and confirm threads from each org appear (repo.full_name
  prefix), then spot-check 2-3 thread GETs show `unread: false`. The
  default `?all=true` paginate sorts by last_read_at and can return only
  OLD threads — always add `sort=updated&direction=desc`. A quiet org
  contributing ZERO threads is legitimate; prove visibility with one
  direct `gh api repos/<org>/<repo>` GET instead of waiting for a thread.
- **Read `state`/`merged` on the subject before acting.** `assign`,
  `author`, and `review_requested` echoes fire on closed issues and
  already-merged PRs constantly; a Team `core` review request is
  human-gated, never agent-actionable (check GraphQL `reviewRequests` when
  REST `requested_reviewers` is empty). Match each thread against
  `references/known-noise.md` before spending a report bullet.
- **A re-requested review on an unchanged head is a duplicate.** Compare
  the notification's head sha against the sha cited in the account's
  newest review: same sha + no newer comments = mark read, no
  re-verification comment.
- **GitHub code-search index is stale** — `search/code` still lists files
  deleted at head. To prove a deletion is complete, list the tree at head
  (`git/trees/<sha>?recursive=1`) and grep imports at that ref.
- **`gh api` has no `-s` shorthand** — silent is `--silent` (a bare `-s`
  fails the whole PATCH with a usage dump); loop mark-reads as
  `gh api -X PATCH notifications/threads/<id> --silent && echo ok`.
- **`gh --jq` string interpolation silently drops the whole line when an
  interpolated array is empty** (rc 0, no output): never interpolate an
  open-ended iterator inside a string — use
  `ru=\(.requested_reviewers | map(.login) | join(","))` instead. When a
  `--jq` call returns empty-but-rc-0 on some items and works on others,
  suspect this before suspecting the network.
- `PATCH /notifications/threads/<id>` is per-thread and silent on success —
  mark-as-read runs AFTER the reply posts, or the thread vanishes from the
  queue with the answer never written.
- A reply as the org identity on a maintainer's repo reads as bot spam —
  answer only where the scope's identity is a recognized collaborator;
  otherwise report the thread instead.
- Threads marked read by the web UI mid-run vanish between listing and
  PATCH — a 404 on mark-read is benign; do not retry-loop it.
- **A failed sweep run strands nothing.** Unread threads persist in the
  queue until marked read; provider deaths (422 serialization bugs, 402
  billing blips) just mean the next run re-walks the queue — do not treat
  them as a notification-API issue.

## Verification

```bash
gh api /notifications --paginate -H 'Accept: application/vnd.github+json' --jq 'length'
gh api notifications/threads/<id> --jq '.unread'  # false for every processed thread
```

Report states: threads read, acted (links to replies), human-gated bullets,
noise skipped, threads marked read.

## Memory loop

In memory-equipped environments, close the loop around the report:
`honcho_search "notification sweep"` and `honcho_context` before reporting
reuse recurring context (threads a previous run answered, noise patterns
to skip); `honcho_conclude` after it records one line per durable lesson.
Memory-less environments skip this section.

## See also

- `sks-triage` — the umbrella; repo-wide triage when a thread reveals a wider gap.
- `sks-issue` — filing a follow-up issue surfaced by a thread.
- `sks-edit` SKILL.md — prose mechanics for the replies.
