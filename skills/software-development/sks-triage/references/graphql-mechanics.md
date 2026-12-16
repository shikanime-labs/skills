# GraphQL Call Mechanics with gh

One bad selection aborts an entire GraphQL query, and most traps fire
before any state changes. Read this before writing any non-trivial
`gh api graphql` call.

## Passing the query and variables

- **`-f`/`-F` require `name=value` with the equals sign** — a
  space-separated `-f id PVT_...` parses as two positional args and dies
  with "accepts 1 arg(s), received 2" before the query runs.
- **The query goes in the `query` variable.** Working forms: inline
  `-f query='{...}'` (single quotes; GraphQL tolerates single-line
  queries fine), or **file form via `-F query=@file.graphql`** — `-F`
  DOES expand `@file`, and parse errors then cite the file's
  line/column, which makes multi-fragment queries far easier to fix than
  one inline line. **`-f query=@file.graphql` does NOT expand**: `-f`
  sends the literal `@path` into GraphQL and dies with `Expected NAME,
  actual: DIR_SIGN ("@")` — the `@` expansion lives on `-F`, not `-f`.
  Inline queries with nested inline fragments also break shell quoting
  with a cryptic "Expected one of SCHEMA…" parse error — prefer the
  `-F @file` form for those.
- A third clean form for fragment-heavy or variable-heavy queries:
  `gh api graphql --input file.json` with a JSON body
  `{"query": "...", "variables": {...}}` — no shell quoting at all, and
  typed variables (Int/ID) go in `variables` instead of `-F`. A bare
  `.graphql` file passed to `--input` is a 400 "Problems parsing JSON" —
  the JSON wrapper is mandatory; wrap the query in a scratch `.json` via
  a scratch `.py` (inline `python3 -c` is blocked on webhook routes) or
  use the `-F query=@file.graphql` form instead.
- **`-q` is `--jq`**: passing the query there parses fine but dies with
  "A query attribute must be specified and must be a string". **The same
  error also fires when `-f`/`-F` variables are passed but the query has
  no `query($var: Type)` signature declaring them** — every undeclared
  variable is rejected as a bogus "query attribute". Either inline the
  values in the query string or declare every variable in the signature;
  one stray `-f` kills the whole call.
- **`-f` sends every value as a String — Int/Boolean variables need
  `-F`.** `projectV2(number: $num)` with `-f num=4` fails "Could not
  coerce value \"4\" to Int", and when the call is inside `$(...)` the
  error body lands in the captured variable and cascades into a nonsense
  `node(id:'{...}')` NOT_FOUND that masks the real cause. Use `-F` for
  every non-string variable (`-F num=4`, `-F first=100`); `-f` is only
  correct for String/ID vars.
- **`after:` rejects a null cursor** — passing `-f cursor=null` fails
  with `ARGUMENT_ERROR: after does not appear to be a valid cursor` even
  when the query otherwise parses; omit the `after` argument and its
  variable entirely on the first page and pass only a real cursor when
  paging.

## Reading the response

- **`gh api graphql --jq` runs against the FULL `{"data":...}`
  envelope** — unlike REST `gh api` paths, a `--jq` filter written
  against the inner payload dies with `cannot iterate over: null`, which
  reads like an empty result. Prefix every graphql `--jq` with the
  resolution path (`.data.organization.projectV2.items` etc).
- **A query alias renames the response path** — `{ x: organization(...)
  }` puts the payload at `.data.x`, not `.data.organization`; a `--jq`
  still pointing at the unaliased path prints nothing and masquerades as
  an empty result. Match the jq path to the alias, or drop aliases until
  the shape is confirmed.
- **The GraphQL node type must match the item kind** —
  `node(id: <PR node_id>) { ... on Issue { projectItems ... } }` returns
  `{"data":{"node":{}}}` — an EMPTY node, not an error — when the id is
  a PullRequest. A PR card probe needs `... on PullRequest`. An empty
  node object means wrong type fragment, never "no card".

## Schema traps

- **`repository.name` is a String scalar** on issue-relationship
  connections (`blockedBy`/`blocking`/`parent`) — selecting `name { text
  }` on it fails "Selections can't be made on scalars". Select bare
  `name`.
- **The parent link on `Issue` is `parent`** — `subIssueParent`,
  `parentIssue`, and `subIssuesConnection` are not fields (the sub-issue
  connection is plain `subIssues` with `first:` bounds), and `blocks` is
  not a field either (GraphQL `undefinedField`) — but `blocks` IS fine
  as a query *alias* (`blocks: blockedBy(first:10)` works; the
  undefinedField rule hits field names, not aliases). One bad field name
  aborts the entire query, so validate every selection when batching
  relationship reads.
- **`ProjectV2Owner` has no `login`, and `ProjectV2` has no `name`** —
  `project{owner{login}}` fails `undefinedField`, and so does the issue
  side card probe `projectItems(first:N){nodes{id project{name}}}`
  (`Field 'name' doesn't exist on type 'ProjectV2'`: REST project
  objects carry `name`, the GraphQL node carries `title`). Identify
  boards by `project { number title }` in both shapes.
- **`IssueType.pinnedFields` rejects the obvious projections** — it
  resolves to the `IssueFields` union: `... on ProjectV2FieldCommon {
  name }` inside it fails `cannotSpreadFragment` and a direct
  `nodes{ name }` fails `selectionMismatch` ("Selections can't be made
  directly on unions"). The working projection is the concrete member
  spread — `pinnedFields { ... on IssueFieldDate { name } ... on
  IssueFieldSingleSelect { name } ... on IssueFieldText { name } }` with
  **no `first:` argument** (`argumentNotAccepted`) — verified live;
  author it in a scratch `.graphql` file and pass via `-F query=@file`.
  When live proof is not needed, the org reference's pin table or the
  `issue_field_values` of already-triaged same-type siblings are cheaper
  and sufficient to decide which fields apply.
- **`Issue.projectItems` accepts no `archived` argument** and
  `ProjectV2Item` has no `archived` field — both fail as
  `argumentNotAccepted`/`undefinedField`. A plain
  `projectItems(first:N){totalCount}` is the full membership proof; do
  not chase "maybe it's archived" variants.
- **`Issue.closed` is a Boolean scalar** — selecting `{ date }` on it
  fails "Selections can't be made on scalars". The close timestamp lives
  on the REST envelope (`closed_at`), not on a GraphQL `closed` object.
- **`ProjectV2` itself has no `totalCount`** —
  `projectV2(number:$num){totalCount}` fails `undefinedField` and
  aborts the query; the count lives on the `items` connection:
  `projectV2(number:$num){items(first:100){totalCount}}`. Likewise
  **`ProjectV2ItemFieldTemplateValue` is not a GraphQL type** — a
  fragment condition on it fails `undefinedType` and kills the whole
  query; for board field inventories stick to the
  `ProjectV2FieldCommon`/`ProjectV2SingleSelectField` fragments or just
  use `gh project field-list`.
- **`addCloseIssueReferences` / `removeCloseIssueReferences` payloads
  expose no usable return object** — `AddCloseIssueReferencesPayload`
  has no `pullRequest` and no `pullRequests` field, and `Issue` has no
  `closingIssuesReferences` (each wrong selection is `undefinedField`
  and aborts the mutation). Select `clientMutationId` — the only
  verified selection — and prove the link with a separate PR-side read
  (`pullRequest{closingIssuesReferences(first:10){nodes{number}}}`).
  The input shape is `issueId` (singular) + `pullRequestIds` (plural
  list); the mirrored `pullRequestId`/`issueIds` form is rejected with
  `missingRequiredInputObjectAttribute` naming both halves.
