# Dropping and Reopening on Operator Direction

The full procedure behind the two consent words in the body. Read this
before acting on an explicit "drop <PR>" or "reopen and merge".

## Dropping a PR on operator direction

An explicit "drop <PR>" is operator consent to abandon, not to merge —
the landing gates do not run. Read the linked issue's LIVE close state
FIRST
(`gh issue view <N> --json state,stateReason,closedByPullRequestsReferences`
plus its last comments): a `NOT_PLANNED` operator close that names a
superseding PR or a parked fix is the recorded direction — cite it in
the close comment, never reopen it, and never close an open linked
issue on your own word. Then `gh pr close <M>` with a trail comment
naming why, tear down the head branch with the same probe-then-delete
as post-merge step 7 — a close deletes the remote branch only in some
configurations — and read the close back (`--json state,closedAt`)
before reporting. A dropped PR closes nothing: the linked issue keeps
whatever state the operator gave it.

## Reopening a closed PR

An explicit "reopen and merge" is the per-PR landing consent; it covers
the named PR only — not its siblings, pair, or stack. Restore the
branch at the exact closed sha from `refs/pull/<N>/head` (fetch the
object before pushing — see the landing-gates pitfall),
`gh pr reopen <N>`, re-run every pre-landing gate on the restored head,
then merge pinned to it with `--match-head-commit`. A PR body that
names a paired PR ("these land together") keeps its order: land the
named one, flag the pair as a follow-up, never merge the unnamed one
on the same word.
