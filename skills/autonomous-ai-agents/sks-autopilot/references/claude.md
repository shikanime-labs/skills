# sks-autopilot: Claude Code reference

The Claude Code mechanisms behind the three policies. The scheduler
mechanics live in `sks-schedule` `references/claude.md`; the harness
mapping lives in `sks-harness` `references/claude.md`. Source: the docs at
code.claude.com (`desktop`, `claude-code-on-the-web`, `claude-projects`), read
2026-12-30.

## Policy state

The native toggles are the record. Read them, honor them, and never shadow them
with a second copy in a scheduled job. Where a policy has no toggle, the
scheduled task that carries it is the record.

## auto-pr

There is no global toggle. A project thread may open a PR on its own for a
concrete change; say otherwise in the project instructions. Elsewhere a
scheduled task completes the unit and opens the PR through `sks-pr`. The job
prompt names the repo and routes to `sks-pr`; it never carries the PR procedure.

## auto-fix

- Turn it on per PR: the **Auto-fix** toggle in the PR's menu in the session,
  `/autofix-pr` on the PR's branch, or a request to watch the PR. Cloud sessions
  need the Claude GitHub App on the repository.
- There is no repository-wide toggle. For a whole repository, use the Claude
  Code GitHub Action where the repository enables it. Otherwise use a scheduled
  task that routes to `sks-converge`.
- A project thread turns it on for the PR it opened. That follow-through is part
  of the request, not this policy (`sks-coordinate`).
- It reacts to failed checks and review comments. It pushes clear fixes and asks
  about ambiguous ones. A moved base raises no event, so read mergeability
  yourself.
- Replies are posted from the person's GitHub account, labeled as Claude Code,
  so the toggle cannot meet the agent-account rule of this policy. Say so before
  turning it on; where the rule is firm, use the scheduled task under the agent
  account.
  Leave auto-fix off where a PR comment can deploy or run privileged jobs.
- Each event wakes a session and spends tokens. Turn it off on a parked PR.

**Merge when ready** in the desktop app arms GitHub auto-merge. It is a landing
step under `sks-land`, never part of auto-fix.

## auto-archive

The desktop app has **Auto-archive sessions after PR merge or close** in its
Claude Code settings. It skips cloud sessions and running ones.

**It can delete files without asking.** Files that Git ignores, such as `.env`,
do not count as changes, and untracked files alone raise no prompt once the PR
merges. Before turning it on, and before each merge, commit the untracked files
worth keeping and copy ignored ones outside the worktree. When the app does ask
about uncommitted changes, cancel and commit them. Reclaim what is left through
`sks-gc`, dry-run first.
