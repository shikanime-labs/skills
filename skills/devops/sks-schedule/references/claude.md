# sks-schedule: Claude Code reference

The Claude Code scheduler mechanics, behind the scheduler surface of
`sks-harness` `references/claude.md`.

## (e) Scheduling

- Claude Code ships no scheduler of its own (docs): the trigger is a
  system cron or launchd entry that runs the headless CLI —
  `claude -p "<prompt>"` scoped by the permission mode and allowed
  tools the run needs. Degrading per `sks-harness`
  `references/harness.md`: a host without a scheduler records the
  no-op.
- The stable job identity is the idempotency key: the entry names the
  repo and the policy it serves, and re-creating the same entry
  updates instead of spawning a twin.
- A headless run cannot prompt interactively (docs): scope it with the
  permission-mode and allowed-tools flags so it cannot escalate or
  stall waiting for an answer.
