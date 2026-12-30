# GitHub Board Commands

Read when a `sks-project` step performs a board read or write — resolving an
ambiguous board, discovering the Status vocabulary, reading, adding, editing
or deleting an item, deciding `done` from live merge state, or probing
Projects V2 through GraphQL; not needed at default skill load. Board
provisioning and the whole-board drift audit stay in
`references/provisioning-audit.md`; owner facts stay in
`references/shikanime.md` and `references/cloud-pi-native.md`.

## Contents

- [List an owner's boards (board resolution)](#list-an-owners-boards-board-resolution)
- [Discover the Status vocabulary](#discover-the-status-vocabulary)
- [Read an item by number (step 1)](#read-an-item-by-number-step-1)
- [Add an item (step 2)](#add-an-item-step-2)
- [Set Status (step 3)](#set-status-step-3)
- [Verify (step 4)](#verify-step-4)
- [Delete an item (cleanup)](#delete-an-item-cleanup)
- [Direct GraphQL probing of ProjectV2](#direct-graphql-probing-of-projectv2)

## List an owner's boards (board resolution)

Ambiguous context: list the board-owner's boards, read the titles, and ask
the user once if still unresolved. The boards belong to the owner, never to
the org — `gh project list --org` is not a flag; pass
`--owner <board-owner>`. The same list yields the project node id the
Status edit needs.

```bash
gh project list --owner <board-owner>
```

## Discover the Status vocabulary

Status field id and column option ids are **per board** — never hardcode
them. Resolve before every edit:

```bash
gh project field-list <number> --owner <board-owner> --format json \
  --jq '.fields[] | select(.name == "Status")'
```

Read `.id` (the Status field id) and `options[].id`/`options[].name` from
the output. The command carries ids and names only — `color` and
`description` are dropped from its JSON, so read those through GraphQL
(`references/provisioning-audit.md`) before claiming an option is uncolored.

A Status write that dies with `single select option Id does not belong to
the field` is usually option drift, not a typo: a sibling session can
rebuild a field's options between two writes (new ids, renamed values,
extra options). Re-run `field-list`, map names to ids fresh, and read the
item's current value back before re-writing — re-issuing the same call
with the stale id fails again and masks the real state.

## Read an item by number (step 1)

`gh project item-list` takes the project number/owner, not a repo, so one
call covers every repo the board tracks. **Set `--limit` above the board's item
count** (`totalCount` in the output). The default 30 truncates and returns "no
item" for real cards.

```bash
gh project item-list <number> --owner <board-owner> --limit 1000 --format json \
  --jq '.items[] | select(.content.number == <N>) | {id, status, title}'
```

In the JSON, field values are lowercase top-level keys such as `status`, and a
field that is not set has no key. There is no `fieldValues` key. Write the output
to a file and parse that, because a terminal can add control characters.

## Add an item (step 2)

```bash
gh project item-add <number> --owner <board-owner> \
  --url https://github.com/<org>/<repo>/issues/<N>
# PRs: same command with the PR URL; content.type tells them apart
```

An added card lands with Status unset. `item-add` prints the item id
(`PVTI_…`) in its success output, but capture it through `--format json` or
take it from the `item-list` read in step 1 by issue number — the text
output elides a long id with `…`, and the elided id fails `item-edit` with
`Could not resolve to a node` while the item still lands in the backlog. On
boards over 200 items the `item-list` verification can miss the new card
(limit truncation), so keep a captured id as the fallback handle.

## Set Status (step 3)

```bash
gh project item-edit --id <item-id> --project-id <project-node-id> \
  --field-id <status-field-id> --single-select-option-id <option-id>
```

Take the ids from vocabulary discovery and `gh project list`. Read the
phase from live state — the issue ledger, PR reviews, or merge state —
never from the last command you ran. This read decides `done`:

```bash
gh pr view <N> --json state,mergedAt
```

`done` is set only after this read confirms `state` and `mergedAt`;
`gh pr merge` success lines prove nothing — never from the merge command's
own success output. A review request decides `review`.

## Verify (step 4)

The printed status equals the intended column, or the move did not happen.

```bash
gh project item-list <number> --owner <board-owner> --limit 1000 --format json \
  --jq '.items[] | select(.content.number == <N>) | .status'
```

## Delete an item (cleanup)

An item added to the wrong project or duplicated during boarding is removed
from the project with `gh project item-delete`, leaving any underlying
issue or PR untouched. In scripts `item-delete` needs the project number
positional plus `--owner` — omit either and it refuses: "project number is
required when not running interactively".

## Direct GraphQL probing of ProjectV2

Prefer the `gh project` CLI (item-list/field-list), it carries the schema
for you. When GraphQL is unavoidable: (1) `fieldValueItems` does not exist
on `ProjectV2Item` — the field values live at `fieldValues { nodes { ... }
}`; (2) the query must be brace-balanced — a single dropped `}` dies with
`Expected one of SCHEMA, SCALAR, TYPE ...` and reads as a broken server;
count braces before sending; (3) break the shape into its own `--jq` filter
— piping the raw query through `grep`/`head` hides which of the two failed;
(4) **introspect before guessing any name** — invented mutations and
doc-era type names each cost a round trip:

```bash
gh api graphql -f query='{ __type(name:"Mutation"){ fields{ name } } }' \
  --jq '.data.__type.fields[].name' | grep -i <verb>
```

The command lists the real mutation names, and
`__type(name:"ProjectV2ItemFieldValue"){possibleTypes{name}}` names the
field-value union members — schema drift makes copied doc names fail (the
single-select member is `ProjectV2ItemFieldSingleSelectValue`). Reading a
card's values by node id:

```bash
gh api graphql -f query='query($i:ID!){ node(id:$i){ ... on ProjectV2Item {
  fieldValues(first:20){ nodes{ ... on ProjectV2ItemFieldSingleSelectValue {
    name } } } } } }'
```

with a `--jq` filter on the non-null nodes — bare `field{name}` on item
values comes back null, so assert on the value name (option names
distinguish the fields), or select it through the inline fragment
`field{... on ProjectV2SingleSelectField{name}}` when you need to filter by
field, and the REST route `repos/<owner>/<repo>/projects/<num>/items/<cardId>`
404s: node-id reads are GraphQL, or `gh project item-list` when the number
is at hand.
