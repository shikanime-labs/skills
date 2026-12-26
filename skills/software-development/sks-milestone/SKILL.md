---
name: sks-milestone
description: >-
  Use when provisioning, assigning or auditing GitHub milestones: milestone
  shape and title convention, release planes per org, drift audit, rename
  backfill.
version: 0.5.1
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-bulk
      - sks-task
      - sks-triage
  hermes:
    tags:
      - github
      - milestones
      - release-management
    related_skills:
      - sks-triage
      - sks-project
      - sks-plan
      - sks-bulk
      - sks-harness
      - sks-task
platforms:
  - linux
  - macos
  - windows
---

# Release Milestones

Owns GitHub milestone mechanics across the target orgs: the milestone shape,
the title convention every surface shares, assignment eligibility, drift
audit and rename backfill. Release planes are org facts — which repos carry
which cadence — and live in per-org references: `references/shikanime.md`
for the shikanime orgs' nixpkgs-release plane, `references/cloud-pi-native.md`
for the semver convention. Load the org reference whenever the target repo is
known.

## When to Use

- "Create the release milestones across the org's repos" — provision a plane
  (`references/shikanime.md` for the nixpkgs plane).
- An issue or PR targets a release — assign the milestone (also reached from
  `sks-triage` sweeps).
- "Which repos still lack the current release milestone?" — audit.
- A release just shipped — close its milestone, provision the next.
- Standardize or backfill milestone titles.

## Milestone shape

| Field    | Value                                                       |
| -------- | ----------------------------------------------------------- |
| title    | per the Title convention below                              |
| due_on   | the release's ship date, full ISO UTC timestamp             |
| state    | open until the release ships, then closed                   |
| description | `<release> (<code name>)` — e.g. `26.11 (Zokor)`       |

The table is the release shape. A goal-class milestone carries `title` and
`state` only — no `due_on` (there is no ship date to commit to; never invent
one), `description` optional.

One milestone per release per repo — no patch granulation unless the org's
plane says otherwise. Provisioning the next release closes the previous
release's milestone on every roster repo.

## Title convention

Milestone titles follow the same title standard as every other org surface
(`sks-commit` subject, `sks-pr` title, `sks-issue` title): plain-English
capitalized text, version identifiers verbatim, no conventional prefixes, no
kebab slugs — the milestone is not the surface to decorate or slugify them.

| Milestone class | Title shape | Example |
| --- | --- | --- |
| Release | `YY.MM` verbatim | `26.11` |
| Semver train | `X.Y.Z` verbatim | `9.28.0` |
| Product train | `vX.Y — <Qualifier>` | `v1.2 — Open World & Progression` |
| Goal | plain English, capitalized, ≤ 72 chars | `Hetzner inference support` |

- Never retitle a version identifier into prose: a `YY.MM`, `X.Y.Z`, or
  `vX.Y — <Qualifier>` title already conforms — adding a `Release` prefix,
  a code name, or any other decoration breaks the addressing contract
  (milestones are addressed by title; the edit commands live in
  `references/github.md` and take the title verbatim).
- A goal title is capitalized text, not a slug: `Hetzner inference support`,
  never `hetzner-inference-support` or `Add the Hetzner inference support
  milestone`. No conventional prefix (`feat:`) — the family bans prefixes on
  every surface.

### Backfill rename

Fixing a drifted title is a PATCH on the milestone — the number is stable,
items and audit history follow the title. The rename command and its
read-back live in `references/github.md`.

Batch shape: every rename lands behind the gated sks-bulk table — repo,
milestone number, old title, new title — approved before the first PATCH.

## Procedure

### 1. Discover the roster

Live enumeration, never a snapshot alone — the roster shifts with renames,
archives, and new repos. The roster test (which repos a plane covers) is an
org fact; `references/shikanime.md` ships the nixpkgs plane's `flake.nix`
probe. Read `references/github.md` when running the loop: it lists every
non-archived repo of the target orgs and probes each for a root
`flake.nix`.

When the live count disagrees with the org reference's snapshot, the live
scan wins — update the snapshot in the same unit.

### 2. Provision (or verify) the milestone

Idempotent per repo — create only when the title is absent. The shape is
the table above; the due date is a full ISO UTC timestamp anchored at
midday, because a midnight anchor lands a day early in western timezones
(the forge stores the date only). The create call, its payload and the
read-back live in `references/github.md`.

A full-roster roll is a gated batch (`sks-bulk` shape): present the table —
repo, action (create / exists / skip), title, due — and wait for approval.
Creation is additive only; never delete or edit an existing milestone here.

### 3. Assign items

Assignment is the triage write (`sks-triage` scope references), by
title; this skill and the org reference own the
eligibility rule they apply. Unrelated work stays milestone-less — an empty
milestone is honest, a wrong one is noise.

### 4. Audit

Read every roster repo's milestones with their open and closed counts —
the audit query lives in `references/github.md`.

Offenders: a roster repo missing the current title; a shipped release whose
milestone is still open; items the plane's eligibility rule marks
assignable but which sit milestone-less (`sks-triage` finds those in its
scan).

### 5. Board drift

Units of a milestone that are in execution mirror onto board cards via
`sks-plan` — the card references the issue, never restates it. Run the
audit with the board read primitives alongside the GitHub
state (read `sks-task` for the board-read primitives): a card
stuck `running` or `blocked` whose issue has moved — closed, retitled, or
off the milestone — is drift between the board and GitHub; surface it in
the audit report, do not silently re-file the card. No board in the
harness → skip this step; the GitHub state is the state.

## Pitfalls

- **Milestones are addressed by title.** The number is not an identifier;
  the number form is refused (the error text lives in
  `references/github.md`).
- **`due_on` needs a full ISO timestamp with timezone**
  (`2026-11-23T12:00:00Z`), not a bare date; the API refuses a bare date
  (the error lives in `references/github.md`).
- **The roster is live, not memorized.** Re-run discovery every cycle; the
  org reference's snapshot dates fast.
- **Closing a milestone does not close its items.** GitHub leaves orphan
  items open with the milestone greyed; sweep them before closing.
- **A due date is a commitment.** It comes from the org's calendar reference
  only; never invent one to fill the field.
- **Version identifiers are titles — never retitle them into prose.** A
  `YY.MM`, `X.Y.Z`, or `vX.Y — <Qualifier>` title already conforms;
  decorating it (`Release 26.03`) breaks the by-title addressing contract
  (Title convention).
- **A rename is a PATCH, never delete-and-recreate.** The PATCH keeps the
  number, and items keep their milestone through a title change; recreating
  drops assignments and the audit trail (Backfill rename).

## Verification

Read back the plane on every roster repo, and the assignment on the item
(the read-back queries live in `references/github.md`).

Conformance audit — every title across the target orgs against the Title
convention table (`$ORGS` from the org reference); the audit loop lives in
`references/github.md`. An empty audit output means every title conforms.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-triage` — per-item assignment during sweeps; this skill is the
  plane owner behind it.
- `sks-commit` / `sks-pr` / `sks-issue` — the family title standard this
  skill's Title convention extends to milestones.
- `sks-project` — the board plane (cards and Status); milestones track
  releases, boards track work.
- `sks-plan` — fills a work milestone with planned units; provisioning the
  plane stays here.
- Harness board primitives — the live execution state of planned units,
  read beside the milestone audit.
- `sks-bulk` — the gated batch shape for a full-roster roll.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-task` for the ledger toolset of the harness in use.
