# Cloud-pi-native Board Facts

- Work tracks the org-owned `Socle` project (project 2, owner
  `cloud-pi-native`, id `PVT_kwDOB87hP84ARdN9`) — the org owns its own
  boards, unlike the shikanime owner-user convention.
- `Socle` is invisible to `yorha-operator`: project graphs, item nodes
  and `item-list` return NOT_FOUND or empty under that identity,
  indistinguishable from real deletion. All card reads and writes
  (item add/edit, Status/Priority fields) run under the `shikanime`
  identity; under the blocked identity a card operation is a reported
  skip carrying the issue node-id for the delegating pass.
- Board mechanics (single-node read-back, GraphQL budget, per-card
  fields) are org-neutral: see `sks-dev` `references/cloud-pi-native.md`.
