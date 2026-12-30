# Fastlane Merge

Self-merge a PR the user designated as trivial. This is a **mutator** of
the landing procedure in `SKILL.md`: it exists to state exactly which gates drop
and which never do. The full gate train (`sks-review` → approval → the landing
gates) stays the default; fastlane is the exception that must justify itself
against the eligibility gate, line by line.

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
  as trivial — that is `sks-pr` + the full gates. Likewise not for
  `risk:high`, `risk:medium`, or unlabeled changes: those ride the
  full gates.

## Eligibility gate (all must hold; any fail → full gates)

Run every check before merging. A `False` is not negotiable: route the
PR to the full gates and say which criterion failed.

1. Risk label. Read the `risk:*` label from the PR and its linked
   issues in one call — the label query lives in
   `references/github-fastlane.md`. The verdict is the highest-severity `risk:*`
   name found:

   - `risk:high` — never fastlane; run the full gates.
   - `risk:medium` — review required before landing; run the
     full gates.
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

   the file and line count query lives in `references/github-fastlane.md`.

4. No trust boundary. No auth, secrets, credentials, network
   policy, IAM, TLS, or dependency-lock changes. A lockfile, `*.enc.*`,
   or anything under `secrets/` disqualifies regardless of diff size:
   the changed-path screen lives in `references/github-fastlane.md`.

5. No schema, migration, or public API surface change.

6. CI green on the current head — a red or pending check never
   fastlanes; the checks command lives in `references/github-fastlane.md`.

## Procedure

1. PR exists and is pushed. Fastlane merges; it does not build. No
   PR yet means ship the unit first (`sks-delegate` → `sks-commit` →
   `sks-pr`), then come back.

2. Run the eligibility gate — risk label first. Any fail →
   the full gates.

3. Keep the conventions gate (Gate 5): commit subject
   plain-English imperative, no conventional prefix, PR title equals
   the commit subject. Verify before merging — the parity query lives in
   `references/github-fastlane.md`. A truncated commit headline that prefixes
   the title is parity, not a mismatch (the headline read truncates long
   subjects; the detail lives with the query). Run the mechanical check via the
   Gate 5 block in `references/landing-gates.md`, which accepts it.

4. Merge pinned to the verified head:

   the merge binds to the exact head whose CI was verified, so a push
   landing between check and merge cannot hijack it, and it bypasses the
   branch protection on `main`. The commands and their flags live in
   `references/github-fastlane.md`.

5. Post the receipt — the one comment fastlane writes, and only
   because a self-merge without review owes the thread an answer:
   what merged, why it skipped the train, how to undo it. It names
   the risk level that justified the lane. This is a reply to the
   merge decision, not an activity log; fastlane posts no other
   progress comment (per the directed-value bar in `sks-comment`).
   The receipt template and the comment command live in
   `references/github-fastlane.md`.

6. Close out. Verify the PR reads merged (the read-back lives in
   `references/github-fastlane.md`); delete the landing branch and remove the
   worktree per post-merge steps 7–8 in `SKILL.md`. If an issue is linked,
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
in `references/github-fastlane.md`.

## See also

- `sks-triage` — assigns the `risk:*` label this gate consumes.
- `sks-pr` — ship the PR fastlane then merges.
- `sks-commit` — conventions kept under fastlane.
- `sks-delegate` — isolation worktree for the change itself.
