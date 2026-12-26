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
- Cheap single-node read-back: keep the item id from `gh project item-add`,
  query that node's `fieldValueByName(name:"Status")`, probe its `__typename`
  first (this gateway's type is `ProjectV2ItemFieldSingleSelectValue`; both
  standard inline-fragment names fail), then select on that.
- `gh project item-list` over the 2000+-item board burns enough of the
  hourly GraphQL budget that a same-hour verification listing trips the
  limiter; use the single-node path above instead of any bulk listing.
