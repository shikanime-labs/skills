---
name: sks-pr
description: >-
  Use when opening a PR in a target-org repo, taking its draft to ready for
  human review, or splitting a mixed commit, stack or PR into single-purpose
  units: push to origin, issue linkage, gates.
user-invocable: false
version: 0.10.0
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-commit
      - sks-converge
      - sks-edit
      - sks-harness
      - sks-issue
      - sks-review
      - sks-task
      - sks-triage
  hermes:
    tags:
      - github
      - pull-requests
      - review
    related_skills:
      - sks-commit
      - sks-harness
      - sks-converge
      - sks-land
      - sks-autopilot
      - sks-edit
      - sks-issue
      - sks-plan
      - sks-review
      - sks-triage
      - sks-task
platforms:
  - linux
  - macos
  - windows
---

# Pull Request

Everything from a pushed branch to a PR that is ready for human review. Run all
of it whenever a session ends with a push to an org repo, not only when someone
asks for a PR: a template, draft state or triage added later costs an extra
round each. Every `gh` command is in `references/github.md`, by step number.

Read when it applies:

- A commit, stack or PR mixes responsibilities: `references/split.md`, before
  anything else.
- A shikanime repo: `references/shikanime.md`. A cloud-pi-native repo:
  `references/cloud-pi-native.md`.
- Squashing, or a squash that went wrong: `references/squash.md`.
- Force-pushing a rewritten branch: `references/git-push.md`.
- Taking the draft to ready: `references/ready-gate.md`.
- Landing: `sks-land`, with `references/pr-landing.md` for stacks. A blocked
  merge: `references/landing-protections.md`. A merge that failed:
  `references/merge-pitfalls.md`.

A run that no person prompted starts in `sks-autopilot`, whose auto-pr policy
decides whether it may open a PR.

## When not to open one

- **No verification-only PRs.** A PR changes what the repo is meant to be. Never
  open one to watch CI, Flux or a webhook react. Prove behavior with live reads
  and a local render, then delete the branch. If one is already open, close it in
  the same turn, with the reason.
- The user said "push to main" or "land it": push directly.

## Procedure

### 1. Branch and commit

Branch from a freshly fetched `origin/main` in the unit's worktree
(`sks-harness` `references/worktree.md`), and commit per `sks-commit`. Never
reset the current checkout to get there.

A planned item keeps its plan's dates (`sks-task`
`references/plan-lookup.md`). A linked issue is optional. When one exists, check
that it is triaged and matches the change. When none does, open without one and
do not create an issue for internal work. An issue-originated webhook continues
the existing issue or card.

### 2. Isolation gate, before every push

- `git diff --stat origin/main..HEAD` lists exactly the intended files. A build
  can add one: `nix build` leaves a `result` link that `git add -A` picks up.
- `git status --porcelain --untracked-files=all` shows nothing unexpected.
- `git rebase origin/main` is clean. In a conflict, keep `main`'s additions and
  your fix. A rebase drops signatures, so sign again.

Before you undo a design because someone corrected it, test the premise of the
correction (`sks-issue` `references/premise-probes.md`), and report the evidence
either way.

### 2b. Template and duplicate check, before writing the body

- Probe both the repo's `.github/` and the org's `.github` repo for a template.
  Its headings win verbatim, even when recent PRs used another shape, and its
  checkboxes stay unticked until they are true. `gh pr create --body` does not
  apply a template for you. With no template, use the fallback shape in `sks-edit`
  `references/github-text.md`. Conventions per repo class are in `sks-edit`
  `references/pr-conventions.md`.
- Search open PRs, and those closed in the last 30 days, by title.
  - An open PR already delivers this: stop, report it, and push to its branch or
    comment there.
  - A closed PR has the same title and body: stop and ask. It shipped or was
    rejected.
  - Your change depends on an open PR: use its branch as the base, and name both
    PRs in the references.

### 2c. Push and open

Push to `origin` as the agent account (`sks-harness`
`references/worktree.md`). Open with an explicit bare `--head <branch>`, base
`main`, `--draft`, and the body as a file. `<org>:<branch>` is only for a fork.
The title is the commit subject.

Request no reviewer: CODEOWNERS does. `sks-triage` requests one only when the PR
has none.

A draft is a holding state. Some repos skip CI on drafts, so a parked draft never
turns green: take it to ready as soon as the change is complete.

### 2d. Read it back

- The PR's commits are exactly yours, the remote head equals `HEAD`, and the
  signature reads verified.
- The merge state is mergeable. It is computed late: `UNKNOWN` means ask again,
  `BLOCKED` means pending checks, and only `CONFLICTING` is a conflict.
- A green check can hide a drift or deprecation warning. Search the run log.

### 2e. After a new push to an open PR

Earlier review is void. Resolve every thread with `sks-converge`, review again
with `sks-review` when logic changed, and check the issue's acceptance items
against the new head.

### 3. Triage, in the same pass

Run `sks-triage` on the PR yourself, now: labels, assignee, milestone, project,
reviewer. A PR with labels only is not triaged. Leave a field empty only as a
decision.

### 3b. Development link

`Refs #N` in the body is only text. The link is the closing-issue mutation
(`sks-triage` `references/pr-scope.md`):

- Fetch the issue's node id for this unit in the same call. An id kept from an
  earlier unit links the wrong issue, and nothing errors.
- A `null` receipt is success. Do not repeat the mutation.
- Check the PR's closing-issues references. The issue's timeline is history, not
  the live link.

### 4. Ready

When CI is green, run the gates of `references/ready-gate.md` in order. The first
failure stops the flip, and any push starts them again. This skill never merges.

## After review

- **After a yes, freeze the content.** Any push voids the approval, and a changed
  design voids the yes. Finish follow-ups before asking.
- In a repo gated by CODEOWNERS, an agent cannot merge, and admin rights do not
  help. Give the person the approve link instead of trying variants.
- When the PR changes what users see, plan a `sks-doc` update after the merge.

## Pitfalls

- **A file value can post its path.** `gh api -f body=@file` sends the literal
  text; `-F` reads the file. Compare the posted length with the file.
- **A branch the user pushed may not show in a clone** that fetches only `main`.
  Ask the API for it, then `git fetch origin <branch>` and use `FETCH_HEAD`.
- **No explanatory comments in edited config or code.** The reason goes in the PR
  and commit body.
