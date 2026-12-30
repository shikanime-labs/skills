# sks-coordinate: Claude Code reference

Which Claude Code surface runs the work, and how a project maps onto this
skill. Source: the docs at code.claude.com (`agents`, `claude-projects`,
`agent-view`), read 2026-12-30. Projects are in beta, so read the docs again
before relying on a limit.

## Choose the surface

| Who coordinates | Surface | Fits |
| --- | --- | --- |
| Claude, inside one session | subagents | noisy reads that return a summary |
| a script | dynamic workflows | too big for a few subagents, or cross-checked |
| a lead session | agent teams | workers that must talk; experimental, off |
| the person | agent view, `claude agents` | independent local sessions |
| Claude, across sessions | a project | many tasks over days, machine off |

Agent teams do not isolate teammates in worktrees: give each its own files.
Projects run at claude.ai/code, in the desktop app and in the mobile app, not
in the terminal CLI.

## A project as this skill

| This skill | In a project |
| --- | --- |
| coordinator | the project conversation |
| thread | a cloud session, or a session on the person's computer |
| standing rules | project instructions, 16,000 characters at most |
| shared memory | project memory; cloud threads read `MEMORY.md` at start |
| states | the groups of the Overview pane |

- The coordinator sees what threads report, not every step.
- A cloud thread starts from each repository's `CLAUDE.md`. It loads the
  repository's skills, but not its `.mcp.json` servers or its
  `.claude/settings.json` hooks, permission rules and `env`.
- A changed project setting reaches new threads, not the running ones.
- A thread on the person's computer uses that machine's tools and settings, but
  starts without the project's memory. Two threads in one folder overwrite each
  other unless each has a worktree.
- The thread that opens a PR watches it with auto-fix on. An idle thread spends
  tokens again on each failed check or review comment: tell it to stop watching
  a PR that is parked.
- The sandbox pauses between turns and may come back as a fresh clone, without
  uncommitted changes.
- Limits given in conversation, such as "at most two threads", are instructions
  that Claude keeps, not a hard cap. Usage per thread is in Project settings,
  under Usage.
