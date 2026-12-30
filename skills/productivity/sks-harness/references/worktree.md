# Unit Worktrees

Read before the first edit of a unit of work, when a push is refused or needs a
given account, and when a worktree is no longer needed. Every skill that changes
code follows this file.

## The rule

Each unit gets its own worktree, started from a freshly fetched `origin/main`.
Never edit in the shared checkout: it may hold someone else's unfinished work,
and it is often behind `origin`.

A checkout that only this session uses is already isolated: a cloud container, a
CI job, a board card that came with a worktree. Branch from `origin/main` there
and skip the next section.

## Open it with the harness

Use what the harness provides, in the place it chooses. It then knows the
worktree and cleans it up.

| Harness | How | Where | Starts from |
| --- | --- | --- | --- |
| Claude Code | the `EnterWorktree` tool, or `claude --worktree <unit>` | `.claude/worktrees/` | the remote default branch, unless `worktree.baseRef` is `head` |
| Hermes | `worktree: true` in the profile for CLI sessions, `/worktree new <unit>`, or `hermes -w` | `.worktrees/` | the fetched remote tip, unless `worktree_sync` is `false` |
| Mistral Vibe | `auto_worktree = true`, or `vibe --worktree` | `~/.vibe/worktrees/` | the remote default branch, fetched first |
| dsh | `git fetch origin`, then `enter_worktree` with `from: origin/main`; experimental, off by default | `.agents/worktrees/` | `HEAD` when `from` is missing |
| none of these | the command below | beside the checkout | `origin/main` |

```bash
git fetch origin
git worktree add ../<repo>.<unit> -b <branch> origin/main
```

Then, inside the worktree:

- Check the base: `git merge-base --is-ancestor origin/main HEAD` exits 0.
- Name the branch after the change with `git switch -c <branch>`. A harness
  picks its own name, such as `worktree-<unit>`.
- Files that git ignores are missing. Install dependencies, and copy only the
  local files that the unit needs.

When the worktree folder shows as untracked in the main checkout, add it to that
clone's `.git/info/exclude`. Never let `git add` pick it up.

A Hermes child started with `delegation.worktree_isolation` branches from the
parent's `HEAD`, not from `origin/main`, and does not see uncommitted edits.
Commit before you delegate, or leave the option off for that child.

## Carry unfinished work

To move only your own files out of a mixed checkout, copy them into the new
worktree. `git restore` and `git rebase` in the shared checkout can drop the
work next to yours.

## Work on an existing pull request

Check its branch out in the worktree, commit on top, and push forward. Do not
open a second PR. Read files at the PR head, because they may differ from `main`.

```bash
git fetch origin <pr-branch>
git worktree add ../<repo>.<unit> <pr-branch>
```

In Claude Code, `claude --worktree "#<number>"` does the same.

## Push as the agent account

Push with the agent account, never the approver's. The credential helper follows
whichever account is active, and other sessions switch it. Under
`require_last_push_approval`, a push by the approver makes their approval
worthless.

```bash
GH_TOKEN=$(gh auth token --user <agent account>) \
  git push -u origin <branch>
```

`scripts/push.py --push-as <agent account>` pushes one commit and opens the PR
under that account.

`gh pr create` that fails with "a pull request already exists" is not an error:
the push already updated that PR. Check that its head is your `HEAD`, and
describe the change in a comment.

## Retire it

- Made by the harness: exit through the harness, or leave it to the harness's
  own cleanup, which keeps worktrees that still hold work. Claude Code cleans up
  only those of subagents and background sessions. After a headless run, or a
  session where you chose to keep the worktree, run `git worktree remove` once
  the unit has landed.
- Made by hand: reclaim it with `sks-gc` after the unit lands or is abandoned.
- Never `rm -rf` a worktree. Uncommitted work is lost with it.
