# JJ Push After a Rewrite

Read before force-pushing a rewritten branch (rebase, `jj describe`,
squash): the bookmark reset that makes the push move, and the guards that
stop a rewrite from clobbering another session's work. The isolation gate
and the conflict check stay in `SKILL.md` step 2.

- After any rewrite of an already-pushed commit (rebase, `jj describe`,
  `jj sign`, squash), read where the bookmark points before pushing:
  `jj bookmark list` next to `jj log -r '@ | @-'`. When the bookmark
  already sits on the rewritten commit, a plain `jj git push --bookmark
  <branch>` is correct and prints `move sideways from <old> to <new>` —
  `jj git push` has NO `--force` and NO `--allow-backwards`; both are
  rejected as unexpected arguments and leave the remote on the stale head.
  Only when the bookmark still names the OLD commit does it need
  `jj bookmark set <branch> --allow-backwards -r @` first (the
  `--allow-backwards` belongs to `bookmark set`, never to the push). Then
  read the remote head back through the API, not `git ls-remote` (a
  jj-native clone has no git remote).
- Before the amend, confirm the live PR head still equals the commit you
  are rewriting: compare the PUSHED commit, never `@` (the working copy is
  always one describe ahead).
- When the live head has MOVED, another session is writing this branch.
  Stop, and read the new head through the API (author, subject, files,
  parent) before any write, then layer your change ON TOP of it: `jj git
  fetch`, then `jj new <branch>@origin`, then edit, describe, and push as
  a forward move.
- Never rewrite, amend, or force-push a branch another session is pushing
  to; a forward commit costs one extra squash and keeps their work intact.
- When the moved head already delivers the same intent as your local
  unpushed fix (read its author, subject, and files first), DROP yours
  instead of stacking — pushing a duplicate lands two commits for one
  change and costs a review round to untangle.
- Same subject and author-date but a different sha means they rebased the
  stack: `jj rebase -r <your-change> -d <branch>@origin` re-seats your
  commit on the rebased head without redoing it.
- A same-sha guard on every push (`gh api .../git/ref/heads/<branch>`
  equals your parent) is what catches the move; check it immediately
  before the push, not once at the start of the edit.
