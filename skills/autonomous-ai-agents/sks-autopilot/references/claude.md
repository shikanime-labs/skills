# sks-autopilot: Claude Code reference

The Claude Code mechanisms behind the three policies. The scheduler
mechanics live in `sks-schedule` `references/claude.md`; the harness
mapping lives in `sks-harness` `references/claude.md`. Grounding: the
shipped docs at code.claude.com are tagged "docs"; the local home
read 2026-12-24 is tagged "observed" — that host carries the home
and the desktop app, the `claude` CLI is not on PATH.

## Policy state

Where the operator runs a managed Claude surface that exposes the
automation toggles natively — open pull requests automatically,
auto-fix pull requests, auto-archive sessions after PR merge or
close — those settings are the record of the three policies. Read
them, honor them, and never shadow them with a second copy in a
cron job. The local CLI home carries no such toggles; there the
roster is the record.

## Triggers

- Headless runs (docs): `claude -p "<prompt>"` runs one prompt
  non-interactively; `--continue` and `--resume <id>` re-enter an
  existing session. System cron or launchd is the scheduler —
  Claude Code ships no scheduler of its own.
- Hooks (docs): the `settings.json` hooks fire around session and
  tool events; they gate or log an unattended run but are not
  schedulers — never stand in for the trigger.
- GitHub Action (docs): the Claude Code action responds to issue
  and PR events on GitHub; granted write permission it can push
  commits and post comments. Where the repo enables it, that is the
  native auto-fix path.

## auto-pr

A scheduled headless run completes the work unit and opens the PR
through `sks-pr` — draft, issue linked — when its gates pass. The
job prompt names the repo and routes to `sks-pr`; it never carries
the PR procedure.

## auto-fix

The GitHub Action path is the default where the repo enables it.
Otherwise a scheduled headless run watches open PRs for failing
checks and review feedback and pushes fixes pinned to the agent
account per `sks-delegate`. Per-project opt-in lives in the repo's
own settings where the managed surface has them.

## auto-archive

Session transcripts live under
`~/.claude/projects/<escaped-cwd>/<session-id>.jsonl` (observed);
worktrees sit under the project's `.claude/`. Archiving removes or
moves the transcript of a session whose PR reached merged or closed,
and reclaims the workspace through `sks-gc` — dry-run first, dirty
and untracked state reported, never deleted.
