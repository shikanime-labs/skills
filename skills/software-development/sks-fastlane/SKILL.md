---
name: sks-fastlane
description: >-
  Use when the user designates a change as trivial and asks for an expedited
  merge: run the eligibility gate — risk label first — then merge once CI is
  green.
version: 0.4.2
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-comment
      - sks-land
      - sks-triage
  hermes:
    tags:
      - fastlane
      - merge
      - hotfix
    related_skills:
      - sks-land
      - sks-pr
      - sks-commit
      - sks-delegate
      - sks-harness
      - sks-comment
      - sks-triage
platforms:
  - linux
  - macos
  - windows
---

# Fastlane Merge

Self-merge a PR the user designated as trivial. This is a **mutator** of
`sks-land`: it exists to state exactly which gates drop and which never
do. The full gate train (`sks-review` → approval → `sks-land`) stays
the default; fastlane is the exception that must justify itself against
the eligibility gate, line by line.

The gate starts from the triage-time `risk:*` label rather than
re-deriving risk at merge time: `sks-triage` assigns the label, and
fastlane consumes it as an eligibility input.

For org-specific conventions (branch protection on `main`, the approval fastlane
replaces), read `sks-harness` `references/shikanime.md` when operating in a
shikanime org.

## When to Use

- "Fastlane this" / "merge it without review, it's trivial".
- A hotfix, small update, or insignificant chore the user does not want
  to sit through the review train for.
- The PR or its linked issues carry `risk:low` — the label that opens
  the lane.
- Not for feature work, refactors, or anything the user did not frame
  as trivial — that is `sks-pr` + `sks-land`. Likewise not for
  `risk:high`, `risk:medium`, or unlabeled changes: those ride the
  full gates.

## Eligibility gate (all must hold; any fail → full gates)

Run every check before merging. A `False` is not negotiable: route the
PR to `sks-land` and say which criterion failed.

1. Risk label. Read the `risk:*` label from the PR and its linked
   issues in one call — the label query lives in
   `references/github.md`. The verdict is the highest-severity `risk:*`
   name found:

   - `risk:high` — never fastlane; route to `sks-land`.
   - `risk:medium` — review required before landing; route to
     `sks-land`.
   - `risk:low` — proceed with the criteria below.
   - No `risk:*` label on the PR or its linked issues — treat it as
     `risk:medium`: unlabeled means full gates. A missing label is an
     unknown, never a label you invent to open the lane.

   Record the level now: the receipt must name the risk level that
   justified the lane.

2. Trivial framing. The change is a hotfix, small update, or
   insignificant chore. Feature work, refactors, and behavior changes
   beyond the minimal fix never fastlane.

3. Small diff. ≤5 files and ≤100 changed lines:

   the file and line count query lives in `references/github.md`.

4. No trust boundary. No auth, secrets, credentials, network
   policy, IAM, TLS, or dependency-lock changes. A lockfile, `*.enc.*`,
   or anything under `secrets/` disqualifies regardless of diff size:
   the changed-path screen lives in `references/github.md`.

5. No schema, migration, or public API surface change.

6. CI green on the current head — a red or pending check never
   fastlanes; the checks command lives in `references/github.md`.

## Procedure

1. PR exists and is pushed. Fastlane merges; it does not build. No
   PR yet means ship the unit first (`sks-delegate` → `sks-commit` →
   `sks-pr`), then come back.

2. Run the eligibility gate — risk label first. Any fail →
   `sks-land` (full gates).

3. Keep the conventions gate (`sks-land` Gate 5): commit subject
   plain-English imperative, no conventional prefix, PR title equals
   the commit subject. Verify before merging — the parity query lives in
   `references/github.md`. A truncated commit headline that prefixes the
   title is parity, not a mismatch (the headline read truncates long
   subjects; the detail lives with the query). Run the mechanical check
   via `sks-land`'s Gate 5 block, which accepts it.

4. Merge pinned to the verified head:

   the merge binds to the exact head whose CI was verified, so a push
   landing between check and merge cannot hijack it, and it bypasses the
   branch protection on `main`. The commands and their flags live in
   `references/github.md`.

5. Post the receipt — the one comment fastlane writes, and only
   because a self-merge without review owes the thread an answer:
   what merged, why it skipped the train, how to undo it. It names
   the risk level that justified the lane. This is a reply to the
   merge decision, not an activity log; fastlane posts no other
   progress comment (per the directed-value bar in `sks-comment`).
   The receipt template and the comment command live in
   `references/github.md`.

6. Close out. Verify the PR reads merged (the read-back lives in
   `references/github.md`); delete the landing branch and remove the
   worktree per `sks-land` post-merge steps 6–7. If an issue is linked,
   leave it open for the user's acceptance — fastlane never auto-closes
   a ledger.

## Pitfalls

- **Fastlane is per-change, not a license.** It fires because THIS
  change is trivial. Three fastlanes in one session means the work is
  no longer trivial — stop and ask the user.
- **No risk label is not a free pass.** Unlabeled defaults to
  `risk:medium` — full gates. Fastlane reads the label `sks-triage`
  assigned; it never invents one to open the lane.
- **A hotfix touching a trust boundary is not insignificant** however
  small the diff — criterion 4 outranks criterion 3.
- **Never fastlane pending or red checks.** Fix, push, re-verify the
  new head, then merge.
- **No receipt = unaccountable merge.** The comment is not optional,
  and it must name the risk level.
- **Linked issues stay open.** User acceptance is the one human gate
  fastlane preserves.

## Verification

The PR reads merged on the verified head, and the last comment is the
receipt, present and naming the risk level. The read-back queries live
in `references/github.md`.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-land` — the full-gate landing this skill mutates.
- `sks-triage` — assigns the `risk:*` label this gate consumes.
- `sks-pr` — ship the PR fastlane then merges.
- `sks-commit` — conventions kept under fastlane.
- `sks-delegate` — isolation worktree for the change itself.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-task` for the ledger toolset of the harness in use.
