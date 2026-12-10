# Shikanime Labs Board Facts

Facts for boarding plan units into a `shikanime-labs` board (loaded by
`sks-plan` when boarding into a shikanime-labs board):

- Family boards: `gh project list --owner shikanime-labs` lists the
  org-owned family boards — the infra/fleet/manifests domain maps to
  `Nishir`; the agent/AI domain maps to `Automata`. File infra units on
  the org-owned domain board.
- Status vocabulary: `Todo` / `In Progress` / `Done`; resolve option ids
  at runtime with `gh project field-list`.
- An infra board may also carry a `Queue` single-select (Ready to land /
  In review / Blocked / Draft) beside Status: a freshly triaged card is
  Status `Todo` with Queue UNSET — do not park new units in `Draft`.
- `gh project item-edit` can set a Queue value but never clear one;
  clearing needs GraphQL `clearProjectV2ItemFieldValue` with
  `projectId` = the PROJECT node id and `itemId` = the ITEM id —
  swapping the two fails NOT_FOUND.
- Working doctrine: see `sks-context` `references/org-scope.md`.
