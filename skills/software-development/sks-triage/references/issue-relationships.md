# Issue Relationships: Parent, Sub-issue, Blocker, Close-links

GraphQL-only mutations and their read-backs. Call syntax and generic
schema traps live in `graphql-mechanics.md`; this file owns the
relationship semantics.

## Parent / sub-issue

**Parent/sub-issue links are GraphQL-only — REST `POST
repos/<R>/issues/<N>/parent` 404s** even with full write rights; do not
burn a write probing it, go straight to the mutation.

When the body states a parent/consumer relationship, wire it with
`addSubIssue` — but the mutation takes the GraphQL **`node_id`**
(`--jq .node_id`); the REST numeric `.id` is the DB id and the mutation
404s as a bare "Not Found". `AddSubIssueInput` accepts no `type`
argument (no "related" sub-kind exists) — a stated blocker is
`addBlockedBy`'s relation, never a typed sub-issue. Direction is
parent→sub: `addSubIssue(issueId: parent, subIssueId: child)`. Reversed
it fails with a misleading "circular dependency" error — that error
usually means the direction is backwards, not that a real cycle exists;
fix it with `removeSubIssue` on the wrong pair then re-add the right way
(`RemoveSubIssueInput` accepts no `removeSourceBranch` key). Verify by
reading `parent` back on the child via GraphQL
(`issue{parent{... on Issue{repository{name} number}}}`).

**`addSubIssue` "duplicate sub-issues / Sub issue may only have one
parent" is ambiguous** — same trap as `addBlockedBy`'s "already been
taken": the link usually already landed (or landed despite the error).
Never report it as a failure from the error text alone; re-read via REST
`GET repos/<R>/issues/<N>/sub_issues` on the parent (see grounding rule
below — the GraphQL connection is not a safe re-read) and report what the
read-back shows.

**Both the child's REST `.parent` field and the parent's GraphQL
`subIssues` connection can read back empty while the link is live** —
neither proves link state. The authoritative read-back is REST `GET
repos/<R>/issues/<N>/sub_issues` on the parent: it lists live children
even when GraphQL `subIssues(first:N)` returns `[]`. Never conclude a
link is missing, or re-attempt the write, from GraphQL alone — a
`duplicate … one parent` 422 after a GraphQL-empty read means the link
existed all along and the write was a no-op, not a failure.

## Blocker (blockedBy)

**blockedBy is a different mutation: `addBlockedBy(input: {issueId,
blockingIssueId})`** — neither `addBlockedByIssueReferences` (422) nor
`addBlockedByRelationship` (undefinedField) exists; go straight to
`addBlockedBy`, and note the input takes `issueId`/`blockingIssueId`,
not `subjectId`/`blockerIds`. Both ids are GraphQL node_ids (resolve
each via `repository(owner,name){ issue(number){ id } }`); `issueId` is
the blocked item, `blockingIssueId` the prerequisite.

**Before writing a stated blocker, read both sides first**: the bare
REST path `repos/<R>/issues/<N>/blocked_by` (without `dependencies/`)
404s even when the link is live — that 404 proves nothing; read via
GraphQL `blockedBy(first:N)` on the blocked item and `blocking(first:N)`
on the blocker. A link already recorded on the peer (the blocker's
`blocking` lists your item) means the relationship is complete — report
it as already-recorded, never re-write it.

**`AddBlockedByPayload` exposes `issue`, not `subject` or
`blockingIssues`** — selecting either of those aborts the mutation with
`undefinedField`. The payload's `issue` selection doubles as the verify
read-back in one call: `addBlockedBy(input:{issueId:$i,
blockingIssueId:$b}){ issue{ id blockedBy(first:10){ nodes{ number } }
} }` — the returned `blockedBy` nodes are the post-write link state;
`clientMutationId` is the fallback selection when you want the write and
the verify as separate calls. The read-side connection on `Issue` is
`blockedBy` — `blockingIssues` is not a field (GraphQL `undefinedField`).

**A REST path for blocked_by also works and takes numeric ids** —
`POST repos/<R>/issues/<N>/dependencies/blocked_by` (via `--input` file,
or plainly `-F issue_id=<numeric>` — no file needed for the headerless
form). A GraphQL `node_id` in `issue_id` is a 422 `Invalid property
/issue_id ... is not of type integer` — resolve the blocker's numeric
`.id` via `gh api repos/<O>/<R>/issues/<n> --jq .id` first. Two body
shapes have been observed: headerless `{"issue_id": <blocker's numeric
id>}` (verified: the read-back then lists the blocker on the blocked
item), and — with header `X-GitHub-Api-Version: 2026-03-10` —
`{"issue_id": <dependent issue>, "blocked_by_issue_number": <blocker>}`.
Key semantics differ per form, so no error text proves direction: a
wrong key is a 422 "missing required key: issue_id", and a swapped
direction can land silently. **The read-back is the only direction
proof** — `GET .../dependencies/blocked_by --jq '[.[].number]'` on the
blocked item must list the blocker; when it lists the wrong side, remove
and re-add with the other key form. The old
`catalyst-preview-2025-04-30` version string is dead: a 400 lists the
supported versions.

**`addBlockedBy` "Target issue has already been taken" is ambiguous** —
the link either already existed or landed despite the error. Never
report it as a failure from the error text alone; re-read `blockedBy` on
the item and report what the read-back actually shows (a confirmed link
is a success, not a failure with a warning).

**The blocked_by read-back can render `.repository` as null** —
`.repository.name_with_owner` prints `null#<n>` even for a live
cross-repo link; verify by `number` + `state` (and resolve the repo
separately from the body's citation), never conclude the link is broken
from a null repository.

**A stated blocker that reads back `closed` means the dependency is
already satisfied** — the prerequisite now exists, so the blocked item is
likely ready to work. Report it as a requalification signal (and a
possible Priority lift if the block was the only severity floor); never
leave a satisfied blocker silently.

**A blocker a comment states for a DIFFERENT item is not a relationship
on the item under triage.** When moved evidence says "PR X lands after
issue Y" or dispositions a gate on some other repo's PR, that gate
belongs to that PR's metadata, not this issue's — no `addBlockedBy`
here; report it as context. Link a blocker only when it gates the
triaged item's own acceptance criteria.

## Pagination bounds on every connection

**All issue relationship connections need explicit pagination bounds** —
`blocking`/`blockedBy`/`subIssues`/`closingIssuesReferences` queries
without `first:`/`last:` fail with `MISSING_PAGINATION_BOUNDARIES` and a
null payload; always write `blockedBy(first:10)` etc. even when few
links are expected. `closingIssuesReferences` additionally **accepts no
`nodes` argument** — `closingIssuesReferences(nodes:10)` is an
`argumentNotAccepted` error; the bound goes on the connection
(`first:10`). An empty `nodes` there means no Development closing link
exists even when the PR body cites the issue in prose — a "Related:"
line is a mention, not a close-link. The connections' `nodes` are Issue
objects directly — `subIssues{nodes{issue{...}}}` fails
`undefinedField` ("Field 'issue' doesn't exist on type 'Issue'"); select
`nodes{number title state}` (or `nodes{... on Issue{...}}`).

## Development (close) links

`closingIssuesReferences`, `linkedItems`, and `linkedPullRequests` exist
only on `PullRequest` (or not at all). Querying any of them on an `Issue`
node fails with GraphQL `undefinedField` — `Issue` has no `development`
field and no `linkedPullRequests` field either. The one valid issue-side
exception is `Issue.closedByPullRequestsReferences(first:N)`: it lists
the PR(s) that closed the issue with `state` and `mergeCommit{oid}` — on
a CLOSED issue one call proves the close-link and its merge at once. On
an open issue it is empty, so for arbitrary Development-link state the
PR-side read remains the proof:

```text
repository{pullRequest(number:){
  closingIssuesReferences(first:10){nodes{number}}}}
```

When the PR number is unknown (issue-side dispatch), discover candidates
from the issue's REST timeline:
`gh api repos/<R>/issues/<N>/timeline --paginate --jq '[.[] |
select(.event=="cross-referenced") | .source.issue | {number,
isPr: has("pull_request"), state}]'` — then confirm each PR candidate
with the PR-side read above. Timeline cross-references are mentions, not
Development links; only the PR-side read proves link state. Parent and
blocker state are separate reads on the Issue node (`parent`,
`subIssues`, `blockedBy`, `blocking` — each with `first:` bounds).

**Fill-mode link from a cited solution PR.** On an issue-side fill
dispatch, an issue body that explicitly cites a solution PR ("Solution
PR: <url>") while the PR's `closingIssuesReferences` is empty is a **fill
gap, not a requalification** — add the link with
`addCloseIssueReferences` (no trail comment; fill only adds) and verify
with the PR-side read-back. The issue node exposes no Development
connection at all, so the check is: resolve the cited PR number from the
body, then read the PR side — empty means the link is missing even
though the prose cites it. Add only when the PR plausibly delivers the
whole issue; a "Related" mention or a partial-scope PR stays unlinked (a
close-link on a partial fix misstates reality).

**Adding a close-link to an already-merged PR closes the issue the
moment the write lands** — the write is a close action, not a metadata
fill: when any criterion stays open (an unticked or pending-decision
box), skip the link and report the deliberate skip with its reason.

**The timeline `connected` event IS the Development link** — unlike
`cross-referenced` (a mention), a `connected` event carries the linked
PR's full object under `.subject` (`state`, `merged_at`, `title`), so one
call — `gh api repos/<R>/issues/<N>/timeline --jq '[.[] |
select(.event=="connected") | .subject | {number, state, merged_at}]'` —
proves both the link's existence and whether the PR merged: the cheapest
closure-evidence probe on an issue-side dispatch. **An empty `connected`
list proves nothing** — a close-link created by a `Closes #N` keyword in
the PR body never emits a `connected` event, so the link can be fully
live while the probe returns `[]`; the PR-side
`closingIssuesReferences` read remains the only membership proof and
must settle any negative from the timeline. Likewise
**`blocking_added` carries the blocker's full issue object under
`.blocking`** (number, title, state, repository) — one timeline pass
enumerates stated blockers without a separate `dependencies/` read;
`blocking_removed` marks a since-dropped link, so count adds vs removes
before reporting a blocker as live. GraphQL
`issueDependencies`/`blockedByDependencies` do not exist on `Issue`
(`undefinedField`, and one bad field aborts the whole query); blocker
reads go through REST `repos/<R>/issues/<N>/dependencies/blocked_by` and
`/blocking`.
