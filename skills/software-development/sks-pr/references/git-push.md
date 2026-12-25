# Git Push After a Rewrite

Read before force-pushing a rewritten branch (rebase, `git commit --amend`,
squash): the lease push that makes the move, and the guards that stop a
rewrite from clobbering another session's work. The isolation gate and the
conflict check stay in `SKILL.md` step 2.

- After any rewrite of an already-pushed commit (rebase, `git commit
  --amend`, sign, squash), read where the branch points before pushing:
  `git branch -vv` next to `git log --oneline -2`. When the branch already
  sits on the rewritten commit, the push needs a lease:
  `git push --force-with-lease origin <branch>` — a plain `git push` is
  rejected as non-fast-forward and leaves the remote on the stale head.
  Then read the remote head back through the API, not by trusting the push
  output.
- Before the amend, confirm the live PR head still equals the commit you
  are rewriting: compare the PUSHED commit, never `HEAD` (the working copy
  is always one edit ahead).
- When the live head has MOVED, another session is writing this branch.
  Stop, and read the new head through the API (author, subject, files,
  parent) before any write, then layer your change ON TOP of it: `git
  fetch origin`, then `git rebase origin/<branch>`, then edit, commit, and
  push as a forward move.
- Never rewrite, amend, or force-push a branch another session is pushing
  to; a forward commit costs one extra squash and keeps their work intact.
- When the moved head already delivers the same intent as your local
  unpushed fix (read its author, subject, and files first), DROP yours
  instead of stacking — pushing a duplicate lands two commits for one
  change and costs a review round to untangle.
- Same subject and author-date but a different sha means they rebased the
  series: `git rebase --onto origin/<branch> <old-base> <your-branch>`
  re-seats your commit on the rebased head without redoing it.
- A same-sha guard on every push (`gh api .../git/ref/heads/<branch>`
  equals your parent) is what catches the move; check it immediately
  before the push, not once at the start of the edit.
