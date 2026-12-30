# GitHub Milestone Planning Commands

The GitHub reads and writes the planning steps name — milestone, issue,
issue-type and board commands. Not needed at default skill load; read
the section a step points at when that step runs.

- [Probe before cutting units](#probe-before-cutting-units)
- [Attach existing units and read the type set](#attach-existing-units-and-read-the-type-set)
- [Milestone due date](#milestone-due-date)
- [Fire the approved batch](#fire-the-approved-batch)
- [Board the set](#board-the-set)
- [Read-back](#read-back)

## Probe before cutting units

Search the upstream repo's issues for a feature the goal would add:

```bash
gh issue list -R <upstream> --search "<feature>" --state all \
  --json number,title,state
```

A CLOSED-COMPLETED feature issue means the work is config, not code.

The milestone convention is visible in the live milestone list:

```bash
gh api repos/<org>/<repo>/milestones --jq '.[].title'
```

A repo already carrying goal-titled milestones alongside the release
train accepts a goal-titled milestone; confirm before minting.

One search pass over goal-adjacent issues and board cards in the target
repo makes the unit cut extend the existing set instead of duplicating
it:

```bash
gh issue list --search "<topic>" --state all
```

## Attach existing units and read the type set

Link an existing open issue to the parent epic with GraphQL
`addSubIssue`: `issueId` is the parent, `subIssueId` the child;
`addParentIssue` does not exist on this API. Read the parent back per
unit before reporting the tree.

The plan reads the repo's type set before choosing one — it is
per-repo, and a repo without an Experiment type takes a hypothesis as
`Feature`, which carries the dates the plan pins:

```bash
gh api repos/<org>/<repo>/issue-types --jq '.[].name'
```

## Milestone due date

No `due_on` unless a real deadline exists: a due date is a commitment,
never invented to fill the field (rule owned by `sks-milestone`).

## Fire the approved batch

`gh issue create` differs from `gh issue edit` in two ways that abort
the whole batch call — the assignee flag is `--assignee`
(`--add-assignee` is edit-only → "unknown flag"), and create accepts no
`--json`/`--jq`; the new issue URL prints to stdout, parse it there.
Dependencies ride creation itself via `--blocked-by`, so open the chain
in dependency order in one pass instead of a second edit round.

Start and Target dates are written per `sks-triage/references/issue.md`.

## Board the set

Probe the board owner live before filing:

```bash
gh project list --owner <org>
```

It lists the org-owned family boards (infra/fleet/manifests domain →
`Nishir`; agent/AI domain → `Automata`) — file infra units on the
org-owned domain board. Resolve column names and option ids at runtime
with `gh project field-list` or the `ProjectV2SingleSelectField.options`
GraphQL probe; never reuse ids or names read in an earlier session.

`gh project item-add` + `item-edit` work for these boards even when a
metadata probe reports "no accessible projects (needs project scope)" —
that probe uses a different auth path and its empty result is not a
gate. `gh project item-edit` can set a Queue value but never clear one;
clearing needs GraphQL `clearProjectV2ItemFieldValue` with `projectId` =
the PROJECT node id and `itemId` = the ITEM id — swapping the two fails
NOT_FOUND.

The plan takes the item id for `item-edit` from `gh project item-list`
filtered on `content.number`: `item-add` prints a long node id that a
`grep -oE | head` capture truncates, and the truncated id fails with
"Could not resolve to a node" while the item sits in the default column.

```bash
gh project item-list <board> --owner <board-owner> --limit 1000 \
  --format json
```

## Read-back

```bash
gh api repos/<org>/<repo>/milestones --jq '.[].title'   # milestone exists
gh issue list -R <org>/<repo> --json number,milestone \
  --jq '.[] | select(.milestone.title == "<goal>") | .number'
gh project item-list <board> --owner <board-owner> --limit 1000 --format json \
  --jq '.items[] | select(.status == "Ready") | .content.number'
```
