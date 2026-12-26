---
name: sks-moderate
description: >-
  Use when hiding, unhiding, or moderating comments on GitHub issues, PRs, or
  discussions, or locking conversations: Hide-feature classifiers, GraphQL
  mutations, REST locks, verification.
version: 0.3.1
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on: []
  hermes:
    tags:
      - moderation
      - github
      - graphql
    related_skills:
      - sks-comment
      - sks-converge
      - sks-triage
      - sks-commit
      - sks-harness
platforms:
  - linux
  - macos
  - windows
---

# Comment Moderation

Moderate issues, PRs, and discussions with the Hide feature — a hide is a
minimize and an unhide is an unminimize; the operations live in
`references/minimize-procedure.md`. Moderation exists
to improve readability: fold what a reader should skip, keep everything
reversible — Hide never deletes and never edits, every moderation is
one mutation away from undone.

## When to Use

- A comment hurts thread readability: resolved, outdated, duplicate,
  off-topic, low-quality, spam, or abusive.
- A hidden comment must come back — the classifier was wrong, or the
  context changed.
- A triage pass in `sks-triage` flagged comments to fold.

Not this skill: deleting comments or editing content — that is
enforcement, not moderation. Locking a conversation IS this skill when
the operator asks for it (below); blocking users is not.
Extraction of comments, the directed-value bar a comment must pass, and
the update/rectification paths live in `sks-comment`; triage passes that
surface moderation targets route their fold decisions here.

## Procedure

Six steps, mechanics in `references/minimize-procedure.md` — read it when
executing a moderation: permission pre-check (moderation rights on the
repo), resolve the comment's node ID (never the numeric id the REST read
returns), hide with the matching classifier, verify by read-back not
mutation return, unhide, and for PR review threads - hide is not resolve
(`sks-converge` owns thread resolution).

Locking conversations (freeze participation, reason recorded) is also
in the reference.

Done when the targeted comment flipped and only that comment changed state.

## Pitfalls

- **REST cannot hide.** `minimizeComment` and `unminimizeComment` are GraphQL
  mutations; REST only reads the result.
- **The wrong id fails.** Mutations take the GraphQL node ID, never the REST
  `databaseId`.
- **A mismatched inline fragment returns null, not an error.** A PR review
  comment is a `PullRequestReviewComment` with a `PRRC_` id, not an
  `IssueComment`.
- **Hide is not resolve.** Hiding a review comment leaves its thread open.
- **Bots are exempt.** Output from recognized automation is signal; never
  fold it.

## Verification

Read the state back, never trust the mutation return: `.minimized.reason` for
issue comments, `isMinimized` through GraphQL for review and discussion
comments, `.active_lock_reason` for a lock. The commands are in
`references/minimize-procedure.md`.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-converge` — resolving PR review threads, the resolve side of
  step 6.
- `sks-triage` — the triage passes that surface moderation targets.
- `sks-commit` — commit conventions for this repo.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-task` for the ledger toolset of the harness in use.
