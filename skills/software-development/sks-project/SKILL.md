---
name: sks-project
description:
  "Use when tracking issue/PR advancement on an org board: resolve the board
  from context or provision one, set Status to the real phase, audit drift."
version: 0.6.1
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - github
      - projects-v2
      - board
    related_skills:
      - sks-triage
      - sks-issue
      - sks-pr
      - sks-land
      - sks-plan
      - sks-context
platforms:
  - linux
  - macos
  - windows
---

# Board Tracking

Track issues and PRs on the org's Projects V2 boards (the board owner —
user, org, or team — is an org fact; for shikanime, read
`references/shikanime.md`, for cloud-pi-native,
`references/cloud-pi-native.md`). `sks-project`
owns a dedicated board per catalog — reuse a
pertinent existing board when one covers the context, provision a new one
when none does. Status is the real phase of the work: advanced once per
transition, reset on reversal, never guessed from stale output — re-read the
live item before acting.

The board is the tactical surface where the works of teams are organized;
strategy is `sks-plan`'s plane. Before any
`jj workspace add`, read the Status column of the board your work belongs
to, pass the admission gate, and take the next card from the rightmost
active column. Re-scoping or a new priority signal updates the card
immediately — the board reflects reality before other work proceeds.

Rare paths live in `references/provisioning-audit.md` — read it when no
pertinent board exists for the family, when auditing Status drift across a
whole board, or when backfilling an owner's existing boards to the template
(field gaps, option colors, a survey gated on an approved change table).

## Division of labor: reporting board vs execution board

Two boards, two audiences. The GitHub Projects board is the org-facing
reporting view — humans read Status there. The harness work board is the
agent-facing execution state: the dispatcher claims `ready` cards and spawns
the assigned profile in an isolated workspace. The GitHub issue is the
external contract, the PR is the artifact, and card metadata carries the
evidence. One card per unit of work: the card references the issue, never
restates it.

Status maps onto card state:

| Projects phase | Board card state                           |
| -------------- | ------------------------------------------ |
| ready          | `ready` (or `todo` while parents are open) |
| active/review  | `running`                                  |
| parked/blocked | `blocked` with a `kind`                    |
| done           | `done`                                     |

A card created on the harness board sits in `todo` until every parent is
done, then auto-promotes to `ready`; the dependency edge links parent and
child. When running under the Hermes harness, read `sks-context`
for the create/link primitives. The drift audit checks both boards: a
`done` card whose Projects item still sits in `active` is drift exactly
like a merged PR whose item never moved.

The two boards must not diverge. When a card completes, the Projects
Status follows in the same unit; when a human moves a Projects item, the
card follows via comment/state reconciliation (primitives in
`sks-context` under the Hermes harness). A child self-report is
never proof — verify the live issue/PR state before completing the card or
flipping the Status. No board in the harness: degrade gracefully — the
Projects board and the existing ledger carry the work state alone.

## Board resolution (from context)

Pick the board from the unit's family, never by habit. The board-per-family
table — and the per-team default each org falls back to when no family
matches — are org facts (read `references/shikanime.md`).

Ambiguous context: `gh project list --owner <board-owner>`, read the titles,
and ask the user once if still unresolved. A unit lives on exactly one board.
No pertinent board exists: provision one
(`references/provisioning-audit.md`), never misfile a unit onto
an unrelated board.

## Admission gate

An agent may refuse a card. Work piled past a limit blocks other people's
work, so the refusal protects them. Before any pull, a new workspace, or a
claim on either board, count the cards in the board's active columns, `In
progress` and `In review`, and the agent's board cards that are `running`
or `review`. At or above the limit on either board the pull is refused: the
card stays where it is, nothing is parked or closed, and the report names
the gate, the count and the active unit that must land first. The limit is
an org fact: read `references/shikanime.md`.

```bash
# limit: the org's admission limit, from references/<org>.md
LIMIT=<limit>
python3 <skill-dir>/scripts/admission.py <board-owner> <number> "$LIMIT"
# board card count under the Hermes harness: read `sks-context`
# for the CLI read and the ADMIT/REFUSE jq verdict it feeds
```

Read each exit code. The script exits 0 on `ADMIT`, 1 on `REFUSE` and 2
on a failed read, which prints no verdict; a missing verdict means no
pull. A harness without the Hermes CLI has no board read: the Projects verdict
alone decides. Either `REFUSE` refuses. An active card that already
landed is drift, not load: discharge it first. A refusal is a status word
in the `sks-tldr` block, never a card move. A user's explicit
instruction to take the card overrides the refusal, and the report
records the override.

## Phase map

Column names differ per board; the phases are the same. Advance on the
signal, reset on reversal:

| Card   | Phase        | Signal that fires the move                     |
| ------ | ------------ | ---------------------------------------------- |
| Issue  | ready        | triage complete (labels, milestone, board)     |
| Issue  | active       | isolation workspace created for its fix        |
| Issue  | done         | issue closed deliberately, ledger N of N       |
| PR     | active       | PR opened from the isolation workspace         |
| PR     | review       | review requested (approver assigned)           |
| PR     | done         | PR merged (squash landed on `main`)            |
| Either | parked       | explicit rationale required                    |

The `review` signal fires once, at the review request — not on every push to
the branch. Do not reset a merged PR's card to a backlog column when the
issue that spawned it stays open for follow-on work: that issue gets its own
card.

## Vocabulary discovery (per board, at runtime)

Status field id and column option ids are **per board** — never hardcode
them. Resolve before every edit:

```bash
gh project field-list <number> --owner <board-owner> --format json \
  --jq '.fields[] | select(.name == "Status")'
```

Read `.id` (the Status field id) and `options[].id`/`options[].name` from the
output; the phase map above tells you which option name the next move needs.
The command is the source of truth — boards may gain or rename columns. It
carries ids and names only — `color` and `description` are dropped from its
JSON, so read those through GraphQL
(`references/provisioning-audit.md`) before claiming an option is uncolored.
Column names differ per board beyond the lifecycle five: some boards encode a
domain pipeline (production stages, a discovery funnel) and resolve as-is —
map the phase onto the nearest domain column instead of renaming it.

A Status write that dies with `single select option Id does not belong to
the field` is usually option drift, not a typo: a sibling session can
rebuild a field's options between two writes (new ids, renamed values,
extra options). Re-run `field-list`, map names to ids fresh, and read the
item's current value back before re-writing — re-issuing the same call
with the stale id fails again and masks the real state.

## When to Use

- An issue or PR is created, triaged, opened, merged, or reset.
- Onboarding an unboarded issue/PR to the board its context resolves to.
- "What should I work on next?" — read the board, pass the admission gate,
  pick from the rightmost active column.
- A card is about to be pulled or claimed: the admission gate decides.
- Auditing Status drift between the board and reality.

## Procedure

### 1. Resolve the board, then the item id

`gh project item-list` takes the project number/owner, not a repo, so one
call covers every repo the board tracks. **Always pass `--limit 200`** — the
default 30 truncates and returns "no item" for real cards:

```bash
gh project item-list <number> --owner <board-owner> --limit 200 --format json \
  --jq '.items[] | select(.content.number == <N>) | {id, status, title}'
```

A missing hit means the card is not onboarded — add it in step 2. Entry
gate: the issue is triaged (`sks-triage`) before it boards — Status
mirrors the triaged phase, and an untriaged card has no phase to mirror.

### 2. Onboard if absent

```bash
gh project item-add <number> --owner <board-owner> \
  --url https://github.com/<org>/<repo>/issues/<N>
# PRs: same command with the PR URL; content.type tells them apart
```

An added card lands with Status unset. Set it immediately (step 3) — an
unset status is invisible on every board view. `item-add` prints the item
id (`PVTI_…`) in its success output, but capture it through `--format json`
or take it from the `item-list` read in step 1 by issue number — the text
output elides a long id with `…`, and the elided id fails `item-edit` with
`Could not resolve to a node` while the item still lands in the backlog. On
boards over 200 items the `item-list` verification can miss the new card
(limit truncation), so keep a captured id as the fallback handle.

### 3. Set Status to the real phase

```bash
gh project item-edit --id <item-id> --project-id <project-node-id> \
  --field-id <status-field-id> --single-select-option-id <option-id>
```

Take the ids from vocabulary discovery and `gh project list`. Read the phase
from live state — the issue ledger, PR reviews, or merge state — never from
the last command you ran. `gh pr view <N> --json state,mergedAt` decides
`Done`; a review request decides `review`.

### 4. Verify

```bash
gh project item-list <number> --owner <board-owner> --limit 200 --format json \
  --jq '.items[] | select(.content.number == <N>) | .status'
```

The printed status equals the intended column, or the move did not happen.

## Pitfalls

- `gh project list --org` is not a flag — the boards belong to the org's
  board-owner user (an org fact, per `references/shikanime.md`); pass
  `--owner <board-owner>`. The orgs themselves own no boards.

- **Board must match the unit's family.** A card on another family's board
  is misfiled: resolve again, then `item-delete` + re-add if wrong.

- **Item ids are scoped per project.** Never reuse an id resolved on one
  board against another.

- **Field/option ids are not names and are per board.** Resolve them with
  `gh project field-list` at runtime; a hardcode rots the moment a column is
  renamed — and an option id retyped by hand from an earlier probe silently
  lands on the neighboring option (single-select ids differ by a few hex
  digits); capture the id programmatically at write time, never from reading
  an earlier output. Boards created independently mint different ids for
  same-named columns.

- **`item-delete` in scripts** needs the project number positional plus
  `--owner` — omit either and it refuses: "project number is required when
  not running interactively".

- **Unset Status after `item-add`** is silent: no error, no column. Always
  follow an add with an edit.

- **Direct GraphQL probing of ProjectV2 has standing traps — prefer the
  `gh project` CLI (item-list/field-list), it carries the schema for you.**
  When GraphQL is unavoidable: (1) `fieldValueItems` does not exist on
  `ProjectV2Item` — the field values live at `fieldValues { nodes { ... } }`;
  (2) the query must be brace-balanced — a single dropped `}` dies with
  `Expected one of SCHEMA, SCALAR, TYPE ...` and reads as a broken server;
  count braces before sending; (3) break the shape into its own `--jq`
  filter — piping the raw query through `grep`/`head` hides which of the two
  failed; (4) **introspect before guessing any name** — invented mutations
  and doc-era type names each cost a round trip:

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

  with a `--jq` filter on the non-null nodes — bare `field{name}` on item values
  comes back null, so assert on the value name (option names distinguish the
  fields), or select it through the inline fragment
  `field{... on ProjectV2SingleSelectField{name}}` when you need to filter by
  field, and the REST route
  `repos/<owner>/<repo>/projects/<num>/items/<cardId>` 404s: node-id reads
  are GraphQL, or `gh project item-list` when the number is at hand. Reading
  a blank mutation echo and linking/unlinking PRs to issues are `sks-pr`
  pitfalls — the mutation echo is a success, not a no-op.

- **Stale output lies after merge.** `gh pr merge` success lines prove
  nothing; flip to `done` only after re-reading
  `gh pr view <N> --json state,mergedAt`.

## Bulk mutation gate

A batch of Projects V2 writes (iteration moves, drift corrections) is
gated, not fired. Before any batch edit, present the full change table —
item, field, current value, target value — and wait for explicit approval
of that table. "Move them all" or "fix the anomalies" is not approval; a
correction to a closed item must appear in the approved table individually.
Write only the approved fields, then re-read each target (step 4) and
report residual drift. A mid-batch API error stops the phase: report the
confirmed mutations, re-request approval for the rest — never replay the
whole batch blindly. A timed-out or failed write may still have committed
server-side; re-read the item before re-proposing it.

The table is built from a read taken immediately before it is presented, and
re-read immediately before the write — never from a snapshot taken earlier
in the session. A column that was null an hour ago may have been set since;
proposing it as a write asks approval for a no-op, and creating an item that
was restored meanwhile yields a duplicate. Read the live target, then propose;
read it again, then write.

## Verification

```bash
gh project item-list <number> --owner <board-owner> --limit 200 --format json \
  --jq '.items[] | select(.content.number == <N>) | .status'
```

## See also

- `sks-context` — environment and harness facts, tool choice; read it
  first. When running under the Hermes harness, read `sks-context`
  `references/hermes.md` for the harness primitives (execution ledger,
  board/kanban, delegation, CLI).
- `sks-triage` — boards a fresh issue; this skill sets its Status.
- `sks-triage` — PR metadata; `--add-project` before Status here.
- `sks-issue` / `sks-pr` — the phases Status mirrors.
- `sks-land` — the merge gate that fires `done`.
- `sks-plan` — the strategy plane whose approved unit sets this board
  carries.
- `sks-bulk` — batch shape if a drift audit grows beyond one board.

## Cleanup

Resources board work creates, and their removal. Items the
board asked for are deliverables; cleanup covers only what
this session added by mistake or as scaffolding.

### Board items

An item added to the wrong project or duplicated during
boarding is removed from the project (`gh project
item-delete`), leaving any underlying issue or PR untouched.
Verify removal on the board before reporting done.

### Draft issues

Placeholder draft issues created while boarding are closed
once the real issue exists, or deleted when they were never
real. A linked issue that carries the work is never a cleanup
target.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. When running under the Hermes harness, read `sks-context`
for the ledger toolset.
