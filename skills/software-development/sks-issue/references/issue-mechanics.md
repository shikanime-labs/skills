# Issue Mechanics

Clone-free field writes for a freshly created issue. Read when setting
type or metadata on an issue just created, or when the create output is
all you have to work from.

## Clone-free field writes

`gh issue create` prints the issue URL and has no `--json` flag — parse
the number from the URL. The issue type is a GraphQL write,
`updateIssueIssueType(input:{issueId, issueTypeId})`, with `issueId` from
`gh api repos/<R>/issues/<N> --jq .node_id` and `issueTypeId` read from a
sibling issue of the DESIRED type — a same-repo sibling can carry any
type, so copying the first sibling's id sets that sibling's type, not
yours; read the type back with
`gh issue view <N> --repo <R> --json issueType` (outside a Git checkout,
pass `--repo` or the command cannot resolve the repository).
