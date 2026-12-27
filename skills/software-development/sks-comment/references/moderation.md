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

Not moderation: deleting comments or editing content — that is
enforcement. Locking a conversation IS moderation when the operator asks
for it; blocking users is not. Triage passes that surface moderation
targets route their fold decisions here.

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
