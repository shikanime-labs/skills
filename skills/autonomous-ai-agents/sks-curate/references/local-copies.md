# Lessons in Installed Copies

Read this before curating a skill that is also installed as a copy, such as
`~/.hermes/skills`, and before overwriting that copy. Sessions write lessons
into the copy, and the next resync deletes them without a warning.

## Find them

Check the copy three ways:

1. `git status --porcelain` in the mirror must stay empty between resyncs. A
   manual install has no Git checkout: skip this check there.
2. An empty status does not prove the copy clean. Diff its tree against `main`
   for lessons committed in place (`diff -rq` per skill directory).
3. Read each hunk. Some are unfinished work from another session, not lessons.

## Bring them back

- Show the user each local edit with a suggestion to keep or drop it, and
  change nothing until they choose. A dropped edit may be their own rule. Back
  up the copy first.
- When every line only the repository has is old wording that the mirror already
  corrected, the mirror file is a strict superset: copy the mirror file
  wholesale. Otherwise merge by content, rule by rule, and take the higher
  version number.
- Check each rule by phrase: absent from the target before the edit, present
  after it. A line diff stays nonzero after a reflow and proves nothing.
- Fit a kept lesson into the current text. An old copy can bring back process
  that a later pass removed on purpose.
- Run the repository's lint at once: mirrors tolerate long lines and spacing
  that it refuses.

Ship lessons as their own small PR from a worktree. The copy only tracks
`main`, so never edit it in place. Resync mechanics:
`references/hermes-resync.md`.
