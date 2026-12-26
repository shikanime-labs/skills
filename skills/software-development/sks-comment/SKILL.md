---
name: sks-comment
description: >-
  Use when reading, writing, updating, hiding or moderating comments on issues, PRs, or discussions, or locking a conversation: extraction, the directed-value bar, look-back, Hide classifiers.
version: 0.4.0
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-edit
      - sks-review
  hermes:
    tags:
      - comments
      - github
      - graphql
      - moderation
    related_skills:
      - sks-issue
      - sks-converge
      - sks-discussion
      - sks-harness
      - sks-edit
      - sks-review
      - sks-triage
platforms:
  - linux
  - macos
  - windows
---

# Comments

A comment is a message directed toward an objective: it gives one
reader an information or a value that reader acts on. This skill owns
comment policy — the bar a comment passes before it exists, the
look-back around posting, update/rectification, and moderation (hide,
unhide, lock) — on every GitHub conversation surface.

Boundary map:

- Prose mechanics (no-wrap, `@` escaping, body-file transport): `sks-edit`
  `references/github-text.md`; sentence content (STE): `sks-edit`
  `references/text.md`.
- Bodies are owned by their surface skills: `sks-issue`, `sks-pr`,
  `sks-discussion` — this skill covers comments, never a body.
- Review output (severity labels, inline anchors, one review per head):
  `sks-review`. Thread resolution: `sks-converge`.

## When to Use

- About to post a comment anywhere: run the bar and the look-back
  first.
- "Extract every comment on this issue, PR, or discussion" — the store
  routing below, then the merged list.
- An old comment is wrong or superseded: update, rectify, or hide it.
- "Hide that comment", "unhide it", "lock this conversation":
  Moderation below.
- "Clean up the conversation": maintenance pass.

Not this skill: bodies, review verdicts, thread resolution, creating
or triaging any surface.

## Stores

Three comment stores back every surface; each has one self-contained
reference carrying that usage's identity rules, extraction command,
and mutations — load only the one in play:

| Store | Reference |
| --- | --- |
| Issue/PR conversation comments (the issue and PR comment commands both land here) | `references/conversation-comments.md` |
| PR review-thread comments and review summaries | `references/pr-review-comments.md` |
| Discussion replies | `references/discussion-comments.md` |

A PR is backed by two stores and a discussion body is `sks-discussion`'s
— "all comments on a thread" means every enabled store, merged.
Bots stay in extraction, never moderation (the bot test is in each store
reference).

## Directed-value bar

Post a comment only when it is a message with a direction:

- Directed — names its reader and objective: a reviewer who must
  judge, an author who must fix, a triager who must route.
- **Valuable** — carries new information or value: a finding with
  evidence, a decision, a correction, an answer. The reader proceeds
  differently because it exists.
- **Not prose** — not narration of work ("running the tests now"),
  not status chatter, not a notebook, not an activity tracker: a
  comment whose sole purpose is to record that a step ran ("gate
  green", "pushing now", "landed") logs work the execution ledger
  plus the commit message already log. A comment replies to the
  conversation — it answers someone or hands its reader the next
  action; one that explains a decision and its undo survives this
  gate even when it names a completed step.

Fail any of the three → do not post. Status the user asked for goes to
the user (`sks-tldr`), not the thread.

## Look-back loop (before and after posting)

1. Extract the thread's comments through the store references and
   merge.
2. Check before writing:
   - An existing comment already carries the value → post nothing, or
     reply on that comment's thread.
   - The value exists but drifted stale → update or rectify (below),
     never post a second copy.
3. Post on the correct store; a finding with no line anchor goes
   as a conversation comment, a diff-anchored finding as a
   review-thread comment per `sks-review`'s posting doctrine.
4. Verify by re-reading what landed, from the store's
   authoritative surface — the command's success line proves nothing.
5. Maintenance pass: re-extract, then hide (Moderation below)
   what the thread no longer needs — including your own comment now
   superseded (resolved, outdated, duplicate, off-topic, and low-quality
   are all fair Hide reasons). Bots exempt.

## Update and rectification

- **Own comment, value survives, content drifted** → update in place
  through the store's own mutation (each reference lists it).
  Appending a correction comment forces every later reader to merge
  two texts; update instead.
- **Own comment, factually wrong** → rectify: rewrite the body and
  mark the edit inline (`Edit: <what changed and why>`). A silent edit
  hides the correction from earlier readers.
- **Someone else's comment wrong** → never edit theirs: post the
  rectification as a directed-value comment citing the wrong text and
  the proof, then hide the stale one (as outdated)
  when you hold moderation rights.
- **Deletion** only on your own comments with zero record value —
  double-posts, empty noise. Findings with a resolution trail stay
  visible and get hidden, not deleted.
- **A wrong claim already propagated** (others replied, decisions built
  on it) → rectify with a new directed comment plus hide; deleting the
  root silently orphans the replies.

## Moderation

Moderation improves readability with the Hide feature: fold what a reader
should skip, keep everything reversible. Hide never deletes and never edits.
Read `references/moderation.md` before hiding, unhiding, or locking — it
carries the scope, the steps, and the read-back; the mutations are in
`references/minimize-procedure.md`. REST cannot hide, bots are exempt, and
hiding a review comment does not resolve its thread. Lock a conversation only
when the operator asks for it.

## Shared channels with external parties

A surface that faces external counterparties — a shared channel, a
support inbox — is not a GitHub conversation, and the directed-value
bar is not enough there. An agent sitting in such a channel speaks
only when addressed: a current explicit mention, a recognized
agent-directed command, or a direct reply to the agent requests
participation; historical thread participation, active sessions, and
attachments never confer it, and a message addressed to another human
stays muted. What leaves is external-safe by default: reasoning, raw
exceptions, stack traces, secrets, host paths, system details, and
internal filing notices are never counterparty content. Risky content
— prices, contractual language, legal matters, public posts,
unverified claims — is draft-only: filed for operator approval, never
sent on the agent's judgment. The approval contract that binds an
outbound draft to exact approved text — hashed drafts, epoch
rotation, one durable delivery claim, a pre-draft baseline gate — is
in `references/counterparty-channels.md`.

## Pitfalls

- **Posting without the look-back** duplicates a live comment or leaves
  your own stale one contradicting the new one — both defects this
  skill exists to prevent.
- **NEVER pass a body inline on the command line** — shell expansion mangles
  backticks and `$`; write a file, pass it as the body file, re-read the
  stored body (`sks-edit` `references/github-text.md`).
- **Negations are load-bearing**: "never edit theirs", "bots never
  moderated", "findings are hidden, not deleted" — dropping a `never`
  flips a guard.

## Verification

Done when: extraction covered every enabled store, every posted or
updated comment passes the directed-value bar, the maintenance pass ran,
and re-reads show only the
intended comments changed. Re-read commands are per store, in the
references.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-triage` — the triage passes that surface moderation targets.
- `sks-edit` `references/github-text.md` — prose mechanics; `sks-edit`
  `references/text.md` — sentence content under STE.
- `sks-review` — review verdicts and inline anchors on the diff.
- `sks-converge` — resolving review threads after comments land.
- `sks-issue`, `sks-discussion`, `sks-pr` — the surface bodies.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-task` for the ledger toolset of the harness in use.
