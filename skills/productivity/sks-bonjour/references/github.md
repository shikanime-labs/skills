# GitHub Brief Queries

The GitHub reads the morning brief collects — notifications, review
requests and own PRs, board status — plus the schema and filter pitfalls
the collection hits. Not needed at default skill load; read it when
collecting the brief or verifying its counts.

## Unread notifications

The paginated notification read; count per reason. Read-only — never
touch the read-state:

```bash
gh api /notifications --paginate -H 'Accept: application/vnd.github+json'
```

The brief's unread figure is the same read reduced to a count:

```bash
gh api /notifications --paginate -H 'Accept: application/vnd.github+json' \
  --jq 'length'
```

## Review requests and own open PRs

One aliased GraphQL query per org — batch the orgs into one call; retry
on transport flakes. It returns review requests (direct and team), open
authored PRs with head sha, review state and CI bucket. Drafts and PRs
already approved on the current head are not pending reviews.

Team review requests are human-gated: REST `requested_reviewers` can be
empty while GraphQL `reviewRequests` is not — check GraphQL before
calling a PR unclaimed. An approval on an older sha leaves the PR
pending: compare the head sha against the approved sha.

## Board status

Status of every open card on the scope boards: `node(id:$projectId)` on
the project, its `items(first:, after:)` edges with pagination, and
`fieldValueByName` for the field values. Alias repeated selections.

## Schema and filter pitfalls

- `projectV2(id:)` no longer exists on `Query` — reach a project via
  `node(id:$projectId)`.
- Item ids (PVTI…) come from the project's `items(first:, after:)`
  edges, not from `gh issue view --json projectItems`; a `first:100`
  scan can miss a card on a 100-card board.
- `gh --jq` silently drops a line whose interpolated array is empty
  (rc 0): never interpolate an open-ended iterator inside a string.
