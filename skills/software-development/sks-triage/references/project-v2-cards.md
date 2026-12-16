# Projects V2 Card Mechanics for Triage

Depth for `sks-triage` step 3 when the gap lives on a Projects V2 board
card: detection, onboarding, and the GraphQL shapes that are safe to
trust. Complements `triage.md` (field decisions) and
`cloud-pi-native.md` (org board requirements).

## Detect a missing card

An open issue with zero cards is a fill-empty gap wherever the org's
reference makes a card a required output (on cloud-pi-native, every
issue carries a Socle card) and the org's boards are visible to the
token. Visibility has its own probe — the org's `projectsV2.totalCount`;
0 boards visible makes the card a reported skip, not an onboarding attempt
(`cloud-pi-native.md`). Card lookup:

```graphql
query{repository(owner:"$ORG",name:"$REPO"){issue(number:$N){
  projectItems{totalCount}}}}
```

`totalCount == 0` → onboard; `totalCount > 0` → per-field gap check on the
existing card only. Onboarding during triage overrides the generic
"onboarding is `sks-project`'s job" rule exactly when the org reference
marks the card a required triage output — it already does for
cloud-pi-native.

**Repo-level `has_projects: false` does NOT prove the item has no card** —
org Projects V2 boards accept items from repos with the repo-level
projects toggle off (verified: a shikanime-labs repo probing
`has_projects: false` still carried a live card on the org's Nishir
board). Never skip the card probe on the `has_projects` flag alone
outside the cloud-pi-native-mirror case; the GraphQL `projectItems` read
on the issue node is the only membership proof, in either direction.

**A planning-status chip is not a card field.** GitHub's native
planning statuses (Draft/Backlog/Todo/In progress/In review/Done/Not
planned/Duplicate) render beside the title on the web UI in exactly the
shape a Projects card Status field takes; an "In progress" chip on an
issue whose `projectItems.totalCount` reads 0 is the native status, not
a card. Confirm board membership through the issue node's
`projectItems` probe before reporting a card gap or hunting boards —
and when a closure needs the status moved, the id comes from
`repository.planningStatuses` (`issue-close.md`), never from a Projects
field inventory.

**Timeline events are history, not state.** `added_to_project_v2` and
`project_v2_item_status_changed` (github-project-automation bot) in the
issue timeline prove the item was once onboarded, not that it still sits
on a board — cards get removed after, and status-change events keep
firing on stale links. Current membership is the issue's `projectItems`
connection, never the timeline.

**`projectItems` is the only card lookup.** `Issue.projectCards` is the
legacy REST-era connection — its `Project` node has no `title`
(`undefinedField`, which aborts the whole query) and it does not reflect
Projects V2 state; `Issue.projectV2Items` is not a field either. When a
card query 400s on the connection name, switch to `projectItems`, don't
guess a third variant. The connection hangs off the **Issue** node:
`Repository.projectItems` is not a field — the working path is always
`repository(owner,name){issue(number:N){projectItems(first:N){nodes{id
project{title}}}}}`, never `repository{projectItems}`.

**`projectItems.totalCount` on the issue node is the authoritative
board-membership proof** — `gh project item-list` defaults to `--limit
30` and silently hides everything past that, so absence in its output
proves nothing; always pass `-L 1000` and still cross-check
`gh project view <N> --owner <ORG> --format json --jq
.items.totalCount` before concluding a board does not carry the item
(item-list's own `totalItemsCount` renders `null` in `--format json` —
it is never a usable count; the count lives only on `project view`'s
`.items.totalCount`). On shikanime dispatches the board-card admission
gate is **standing**: every triaged item must carry a card to enter the
pipeline, so always query

```text
repository{issue{projectItems(first:20){
  totalCount nodes{project{number title}}}}}
```

as part of the run — resolve the project live from the issue itself,
never guessed from repo, labels, or milestone. Automata-scope work that
resolves to no board names Automata (shikanime-labs project 5) as the
fallback. `totalCount: 0` is a first-class reported outcome (the pipeline
blocker), never an error and never silently skipped; onboarding stays
`sks-project`'s job, never done here. **Exception:
shikanime-labs/manifests** — there `totalCount: 0` is the repo's
documented normal (no card is required at triage), so a zero count there
is a plain reported no-op, never a pipeline-blocker flag.

## Board inventories (shikanime orgs)

The shikanime-labs boards — Automata (project 5), Nishir (project 4) —
carried only Status and Queue until 2026-12-16; both now also carry
Priority (P0/P1/P2) and Size (XS/S/M/L/XL), so the card-mirror step is
live there. Resolve the board's inventory live (`gh project field-list
<N> --owner <ORG> --format json`, or the `node(id:"PVT_…")` query below)
on every sweep — a stale "no mirrorable fields" note nearly skipped a
real card gap. Mapping read off the skills cards: org Priority Medium or
Low → P2; org Effort Low → S — follow the same-pair sibling on the same
board when one exists; any other pair with no sibling stays empty and is
reported as underivable, never mapped by analogy. Option ids there come
back as raw hex database ids — inline them in the mutation's
`singleSelectOptionId` string; a `-F` variable fails the ID! check. In
that output
`.fields[].type` is only ever `ProjectV2Field` or
`ProjectV2SingleSelectField` — a `select(.type==...)` with an invented
name (e.g. `ProjectSingleSelect`) prints nothing and reads as "no
fields"; prove the inventory by grouping types
(`[.fields[].type] | group_by(.) | map({type: .[0], n: length})`) before
concluding a board lacks a field.

The shikanime-studio boards are the opposite case — the mirror is live
there. Web Properties (project 6) and Reiya (project 4) each carry
Priority (P0/P1/P2) and Size (XS/S/M/L/XL) single-selects, so an item on
both boards needs the mirror applied and verified on **every** board it
sits on. `gh project item-edit --owner shikanime-studio` (full org
login, numeric board positional) lands the single-select writes on these
boards. Board numbers collide across orgs (project 4 is Reiya under
studio, Nishir under labs) — always resolve fields under the board's own
owner, never from the number alone.

## Onboard and set fields

1. Resolve the board once: `organization(login:$ORG){projectV2(number:$N)
  {id fields(first:20){nodes{... on ProjectV2SingleSelectField{id name
  options{id name}}}}}}`.
2. Add the card: `addProjectV2ItemById(input:{projectId, contentId:
  <issue node id>})` → keep the returned item id.
3. Set each single-select through `updateProjectV2ItemFieldValue` with
  `projectId` / `itemId` / `fieldId` (lowercase d) and
  `value:{singleSelectOptionId}`.
4. Read back and assert on the option `.name` values.

Derive card values from item context, never invent: Priority mirrors the
org issue field; Epic/category from the domain sibling cards already
carry; Status from the item's event trail and open-fix-PR state.

## Locating an item's cards and board inventory

Locate an item's cards from its `node_id`:

```bash
gh api graphql -f query='query($id:ID!){ node(id:$id){ ... on Issue {
  projectItems(first:20){ nodes{ id project{ number title } } } } } }'
  -f id="$NODE"
```

**Once the card query returns the board's `PVT_` id, resolve its field
inventory directly by node id** — skip `gh project field-list` entirely,
since it needs the numeric board number plus the full org login and a
guessed number with swallowed stderr prints nothing and reads as "empty
board":

```bash
gh api graphql -f query='{ node(id:"PVT_...") { ... on ProjectV2 { title
  fields(first:25){ nodes { ... on ProjectV2FieldCommon { name dataType }
    ... on ProjectV2SingleSelectField { options { id name } } } } } } }'
```

This also proves the no-mirrorable-fields no-op in one call: request
`project{ id title }` in the card query, then feed the id here.

Then read card values via `ProjectV2Item.fieldValues(first:20)` — unset
fields yield empty nodes, so emptiness is the absence of a typed value,
not a blank name. A single-select value node exposes the option as a
flat `name` scalar — `option { name }`, `value`, and `nameWithHTML` do
NOT exist on `ProjectV2ItemFieldSingleSelectValue` (each fails
`undefinedField` and aborts the whole query; an alias like `name: value`
is still an undefinedField). Inside a `ProjectV2ItemField*Value` type
`field` is a union: `field { name }` fails with `selectionMismatch`;
select the name via `field { ... on ProjectV2FieldCommon { name } }`.

**`ProjectV2Item` has no `fields` and no `field(name:)` field** — the
only card-value readers are `fieldValues(first:N)` and
`fieldValueByName(name:)`. Two `fieldValueByName` calls with different
literal names in one selection set die with "argument conflict" unless
each is aliased (`st: fieldValueByName(name:"Status"){... on
ProjectV2ItemFieldSingleSelectValue{name}}` and likewise for the next
field); the aliased form is the shortest probe when only a few named
card fields matter. A null value there means the card field is unset —
for the shikanime-labs boards that is the expected state, since they
carry no Priority/Effort fields to set.

## `gh project` CLI rules

- **Subcommands take the full org login** — `--owner shikanime-labs`,
  not `--owner shikanime`; the short form fails with `Could not resolve
  to a ProjectV2 with the number N` even though the board exists. The
  `(user.projectV2)` suffix on that error is the diagnostic: gh resolved
  `--owner` as a *user* account — re-run with the org login, don't hunt
  for a different board number.
- `item-list` and `field-list` take `--format json`, not `--json`, and
  their project number is positional — there is no `-P`, `--project`,
  `--project-number`, `-n`, or `--number` flag; every nonexistent-flag
  error dumps full help that reads like the whole command failed — one
  failed call proves the flag set, do not try a third variant.
- **`item-edit` machine flags are `--id` / `--field-id` / `--project-id`** —
  there is no `--item-id`; the human path (`--url` + `--field` + `--value`)
  and the machine path do not mix. `item-add` accepts `--format json` only
  (no `--json`) and echoes the created item's `id` — capture it there instead
  of re-querying.
- **`--format json` cannot combine with `--field`/`--field-id`** — gh
  aborts with "cannot use `--format` with `--field`" before running. To
  read custom card field values (Status, Queue), drop `--format`
  entirely and read the tab-separated column table:
  `gh project item-list <N> --owner <ORG> -L 200 --field Status
  --field Queue | grep <issue-number>` — the row prints
  `...\t<item-id>\t<Status>\t<Queue>`. Per the truncation caveat, a
  grep miss is a hint, never proof of absence.
- In `field-list` output each option is an object — `[.options[]] |
  join(",")` dies with "cannot add: string and object"; jq
  `[.options[].name]`. Options live at `.options[].name` —
  `.configuration.options[]` matches nothing in that output and prints
  empty, which silently reads as "board has no options"; where a
  `field-list --format json` variant does surface
  `.configuration.options`, it renders **null** on option-less
  single-selects, so an unguarded `.configuration.options[]` dies
  "cannot iterate over: null" — guard with
  `(.configuration.options // [])`.
- `gh project list` likewise has no `--json` (`--format json` only), and
  its `--format json --jq '.[] | ...'` can still die with "expected an
  object but got: array" on the bare-array root (`--template` fails on
  the same root too) — when it does, redirect to a file
  (`--format json > file`): the saved envelope is `{"projects": [...]}`,
  so jq `.projects[]` for `{number, id, title}`; or enumerate candidate
  boards via GraphQL `organization.projectV2(number: number)` per board
  number (`-F num=N`), which returns title and items directly.
- **`discover-metadata.py`'s `projects (owner)` section prints bare
  number+title with no owner login** — never feed those numbers to
  `item-list` with a guessed owner; resolve each candidate login's
  board inventory first (`gh project list --owner <login> --format
  json`, org boards under the org login, user boards under the user
  login — the same number can exist under both) and only then sweep the
  boards that actually carry the repo's scope.

## item-list envelope shape and safe filtering

**The envelope shape is not predictable from the flags** — it has been
observed as a bare array and as `{"items": [...]}` across `-L` usage and
gh versions, so `.items[]` can die with "expected an object but got:
array" and `.[0]` with "expected an array but got: object", one error
per guess. Always normalize once with `((.items? // .))` before
iterating — never rewrite a working call to the "other" shape, and never
treat a shape error as proof the board is empty. **A `?`-guarded jq on
the wrong shape is worse than a raw error**: `.items.nodes[]?` on a
bare-array root swallows the shape error and prints empty, which reads
as a clean "item not on board" when the filter simply never ran. The
bracketed membership probe `--jq '[.items[]? | select(...)]'` falls into
the same trap: a `[]` back proves only that nothing matched a filter
that may never have executed — normalize first, and treat any negative
board-membership claim as unproven until GraphQL
`projectItems.totalCount` on the issue node confirms it.

**gh's own `--jq` can reject the bare-array root itself on `item-list`
too** — even a correct `[.[] | ...]` filter dies with "expected an
object but got: array" before the filter runs, so the envelope — not the
filter — is the problem and rewriting the filter never helps (one failed
call is enough to prove it). Recovery: pipe stdout to a scratch python
script (`python3 file.py`, since `-c` is blocked on webhook routes). The
saved shapes differ per subcommand — `project list` saves
`{"projects": [...]}` but `item-list`'s stdout is a bare array — so
parse defensively: `rows = d if isinstance(d, list) else d.get("items",
[])`.

In item JSON `.content.repository` is a plain `owner/repo` **string**,
not an object — `.content.repository.nameWithOwner` dies with "expected
an object but got: string". Filter membership by the string directly:
`select((.content.repository // "") == "owner/repo" and
(.content.number // -1) == N)`. Item rows ALSO carry flat root fields
(`.number`, `.type`, `.title`) beside `.content` — after normalizing the
envelope, `((.items? // .))[] | select((.number // -1)==N)` is the
shortest membership filter and needs no `.content` guard at all.
**`.content` itself has also been observed as a bare typename string
(`"Issue"`) instead of an object** — there, every `.content.number` /
`.content.repository` select silently matches nothing; the root-field
filter survives both shapes, and the typename test in that variant is
`.content? == "Issue"`.

**Cheapest board-membership probe on a small board**: dump
`gh project item-list <N> --owner <ORG> -L 500 --format json` to a
scratch file and `grep -c '"number":<issue-number>'` the file —
shape-agnostic (no `.items` vs bare-array guesswork, no jq), and the
saved file can be re-grepped for other numbers for free.

Quick board-membership check (to justify the "not on a board, onboarding
is `sks-project`'s job" skip) — filter with gh's built-in `--jq`. `-L`
defaults to 30, so always pass an explicit `-L` above the board's item
count or the empty result is pure truncation:

```bash
gh project item-list <N> --owner <ORG> -L 200 --format json \
  --jq '((.items? // .))[]
    | select((.content.__typename // .content.type)=="Issue")
    | "\(.content.number)\t\(.content.title)"'
```

**An empty result from this call is a hint, never report evidence.** A
`[]` here has two indistinguishable causes — truly absent, or a broken
filter (`.content.__typename` and `.content.type` flip which one is
populated across gh builds; a null `.content` row kills an unguarded
select). A report line saying "not on any board (checked boards X, Y)"
is only honest when it cites the issue node's `projectItems.totalCount`
— run the GraphQL check above on the issue's `node_id` and let THAT be
the proof; the item-list sweep is only for enumerating what IS there.

**When GraphQL never recovers, the card check degrades to REST** —
`gh project list --owner <ORG> --format json` enumerates the org's
boards, then `gh project item-list <N> --owner <ORG> --format json` per
board, grepping the output for the issue's URL to prove
presence/absence on boards small enough to stay under the truncation
limit. This is a degraded fallback, never an equivalent: the report must
state the GraphQL `projectItems` proof was unavailable and the no-card
conclusion rests on REST item-list alone — the truncation caveat
applies with its usual force.

## GraphQL shape rules

- Introspect on the first `undefinedField`, never iterate guesses — the
  Projects V2 schema differs per type, so every guessed field costs a
  round trip; one `{__type(name:"…"){fields{name}}}` settles the whole
  shape. Guessing twice without introspecting is the failure mode.
- `ProjectV2` exposes `title`, not `name`, and has **no `item(number:)`
  accessor** — locate a card from the ISSUE side
  (`repository.issue.projectItems`); `projectV2.items` `orderBy` also
  rejects `UPDATED_AT`.
- **Single-select option ids are not stable across board edits** — a
  board-side rebuild of a field's options changes every option id AND
  silently nulls values previously set with the old ids. Resolve option
  ids live immediately before each write; a write rejected with "The
  single select option Id does not belong to the field" means re-resolve,
  never retry. After any board-side edit, re-read your own items' values
  before trusting them — a Status set minutes ago can read back null.
- The single-select option text is
  `ProjectV2ItemFieldSingleSelectValue.name` — there is no `.value` and
  no `.title` on that type.
- On read-back the owning `field.name` can resolve to null through the
  `ProjectV2FieldConfiguration` union (selections cannot be made
  directly on a union) even when the value landed; assert on the option
  `.name`, which is the reliable evidence.
