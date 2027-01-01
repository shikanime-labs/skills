---
name: sks-dev
description: >-
  Use when changing code in a target org's repo — a feature, fix or refactor —
  from its own git worktree to landing: branching, commits, push to origin,
  branch tracking, plain PR merge or direct push.
user-invocable: false
version: 0.19.0
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-comment
      - sks-commit
      - sks-doc
      - sks-edit
      - sks-gc
      - sks-issue
      - sks-land
      - sks-plan
      - sks-pr
      - sks-project
      - sks-review
      - sks-task
      - sks-triage
  hermes:
    tags:
      - git
      - workflow
    related_skills:
      - sks-plan
      - sks-iterate
      - sks-review
      - sks-task
      - sks-swarm
      - sks-commit
      - sks-pr
      - sks-land
      - sks-converge
      - sks-harness
      - sks-comment
      - sks-issue
      - sks-edit
      - sks-gc
      - sks-project
      - sks-triage
      - sks-doc
platforms:
  - linux
  - macos
  - windows
---

# Code Change

One change, from an issue or a request to a reviewed pull request. Org and
harness facts are in `sks-harness`.

## Phases

| Phase | Owner | Done when |
| --- | --- | --- |
| Recall what is known | `sks-doc` `references/knowledge.md` | reused facts named, or none found |
| Discussion, if the direction is open | `sks-issue` | converged |
| Issue: create, triage, refine | `sks-issue`, `sks-triage` | acceptance ledger settled |
| Implement in a worktree | this skill, `sks-edit` | the repo's own checks pass |
| Record docs and lessons | `sks-doc` `references/record.md` | in the diff, or nothing to record and why |
| Commit | `sks-commit` | stored message is right |
| Review | `sks-review` | no blocking finding |
| Pull request | `sks-pr` | open, triaged, ready |
| Land | `sks-land` | merged state read back |
| Record what landing taught | `sks-doc` `references/record.md` | `Recorded:` line in the report |
| Close the issue | `sks-issue` | every item proven |

The discussion and issue phases, and the close, apply only when a linked issue
exists or one is needed. Without one, skip them and create none. An
issue-originated webhook continues the existing issue or card. Never skip
review, required checks or the record.

Move the linked issue's planning status with the work: `In progress` at the
start, `In review` when the PR is ready, `Done`, `Not planned` or `Duplicate`
only at the deliberate close (`sks-triage` `references/issue-close.md`).

## Before starting

- Recall first, per `sks-doc` `references/knowledge.md`: someone may have solved,
  refused or measured this already.
- Picking your own next unit: read the board (`sks-project`), pass its admission
  gate, and take the next card from the rightmost active column.
- A planned item: follow `sks-task` `references/plan-lookup.md`. The plan's dates
  stand; an unplanned item goes back to `sks-plan`.
- An untriaged issue goes to `sks-triage` first.
- Report a missing requirement as
  `BLOCKED: <requirement> — <evidence> — <recovery>`, and carry on with units
  that do not need it.

## Implement

1. Open the worktree per `sks-harness` `references/worktree.md`. Branch names
   are `fix/<slug>`, `feat/<slug>` and so on.
2. Load `sks-edit` and the topic that matches the files. A change to how an
   interface looks follows the design rule in `sks-harness` first.
3. For a behavior change, write the test first and see it fail for the intended
   reason. A failure from broken setup is not that.
4. Run the repo's own pinned checks over what changed. A check that could not
   run is NOT RUN, never PASS. Read `references/verification-gate.md` before
   opening the PR or calling the unit done.
5. Commit (`sks-commit`), then review (`sks-review`). Mark a deliberate shortcut
   in code with a `ponytail:` comment that names its limit and the way out.

**A defect that was there before.** Never absorb it silently and never work
around it. File it (`sks-issue`) and fix it in its own PR, stacked when this unit
needs it (`references/pitfalls.md`).

**Repo class.** A repo with the `doc:` prefix convention gets `doc:` titles. In
an infrastructure repo, evaluate and build before any switch, and check quorum
before touching a control-plane host. Examples in the shikanime orgs:
`references/shikanime.md`.

## Push and open

- Push working branches to `origin`, the org repo, as the agent account
  (`sks-harness` `references/worktree.md`). When the local path and the `gh`
  remote disagree on the owner, the remote is right.
- `Everything up-to-date` can print while nothing moved. Compare the remote head
  with `HEAD`.
- A correction to a pushed PR is a child commit, never a rewrite, once checks or
  a review are attached to its head. A rewrite needs `--force-with-lease`.
- To drop a file from a branch, name it:
  `git restore --source origin/main --staged --worktree -- <file>`.
- Detect protection through rulesets, not the classic branch-protection read.
  Read `references/branch-protection.md` when a push or merge is rejected.
- Open the PR through `sks-pr`, which checks for a duplicate first. Merging is
  `sks-land`. Push to `main` only when the user says "push to main" or "land
  it".

Text for GitHub follows `sks-edit` `references/github-text.md`, and comments
follow `sks-comment`. Pass bodies as files: the shell mangles backticks and `$`
in an inline body.

## Adversarial review loop

When fixes for review findings move the PR head, the review is stale. Repeat
until a full pass comes up empty:

1. Check the new head out in a disposable worktree.
2. Verify each earlier finding again at that head. Probe the fixes: mutation-test
   the regression guard (remove the fix, see the test fail, restore it), trace
   every caller of a changed signature, search for names a rename should have
   removed, and check keys that charts, manifests or templates read.
3. Fix a new blocking or important finding as a child commit, and confirm that
   the PR head moved. It counts when this change introduced it and a call path
   shows it.
4. Post one head-pinned review per head (`sks-review`
   `references/re-review-head-movement.md`).

## After the merge

"Merged" is not the end. Do these in order, also when no issue is linked:

1. Check the live result, not the merge: the running pod, host, site or
   package shows the new value.
2. Open `sks-doc` `references/record.md` and follow it. Whatever cost you time
   or surprised you in this unit is a lesson: write it into the skill or page
   that would have warned you, and open that change as a pull request.
3. Close the linked issue, if there is one, and retire the worktree.
4. Report, with the `Recorded:` line. Do not start a new unit in its place.

## Done

- Done means proven: the checks ran and passed, the PR's state and head were read
  back, and any number you report was measured. Size a PR from
  `git diff --stat origin/main..HEAD`.
- Say exactly what happened: inspected, changed, verified locally, committed,
  pushed, blocked.
- When the same failure keeps coming back, stop retrying and narrow the scope.
- No half-finished migration: a unit leaves the code with as many ways of doing
  the thing as it found, or fewer.
- Retire the worktree per `sks-harness` `references/worktree.md`, or with
  `sks-gc` when it was made by hand. Remove only your own `/tmp` copies.

## Read when it applies

- A git operation went wrong, or a branch must be rebuilt, compared or
  recovered: `sks-commit` `references/git-recovery.md`.
- A commit or PR in the `manifests` repo: `references/git-commit-pitfalls.md`.
- A `gh` command errors, or a PR reads wrong:
  `references/github.md`.
- A cloud-pi-native repo: `references/cloud-pi-native.md`.
- Two clones, dirty copies, or kustomize generator and `patches:` errors:
  `references/pitfalls.md`.
- Removing a seed, upsert, hook or column: `references/producer-removal.md`.
- Renaming a project inside a repo: `references/project-rename-sweep.md`.
- A repo-wide structural audit: `references/structural-audit.md`.
- A pnpm monorepo: `references/pnpm-monorepo.md`. Formatters that fight over
  quotes or key order: `references/css-quote-loop.md`.
- A flake: `references/nix-flake-quirks.md`. Kernel options, comin, or slow
  aarch64 builds: `references/nixos-kernel-config-pitfalls.md`.
- Pinning an image, or a crash loop after a merge:
  `references/image-digest-pinning.md`.
- Gateway routes: `references/route-audit.md`. Moving from Ingress to Gateway
  API: `references/infrastructure-gateway-migration.md`.
- Inference routing: `references/inference-router.md`. Probing its gateway,
  where a bare probe returns 000 by design:
  `references/inference-gateway-probe.md`.
- Live records that drift from manifests: `references/orphaned-record-drift.md`.
- Encrypted files: `sks-edit` `references/sops-secrets.md`.
