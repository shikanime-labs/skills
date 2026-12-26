# Acceptance Ledger

Shared rules for the `- [ ]` tasklist in an issue body. Read it before ticking,
striking, or judging a criterion.

- An unchecked box is not done: report it, never silently mark it done.
- Tick a box only on verified diff, check, or command evidence, posted in a
  comment first. Stale memory or an old comment is not evidence.
- A criterion that quotes a literal `git grep` command goes stale when the work
  moves the symbol to another file. Verify the criterion's **intent** against
  the tests and diff, and report the literal as superseded, never failed on the
  stale grep alone.
- Strike an impossible criterion with a comment; never drop it.
