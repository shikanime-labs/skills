# Harness Delegation Mapping

The fan-out contract is harness-neutral: one child per leaf, the goal carries
the contract, the parent re-verifies every gate. Skill bodies never name the
dispatch primitive; resolve it here.

## Dispatch mapping

The dispatch primitive per harness lives in `sks-context`'s mapping
files, section (d) Delegation and fan-out — `references/hermes.md`,
`references/dsh.md`, `references/vibe.md`, `references/autoclaw.md`.
Claude Code has no mapping file; its dispatch is the Task tool, one
task per leaf.

## Rules that hold everywhere

- One child per leaf; never bundle two leaves (defeats isolation).
- The child receives the contract (workspace path, unit gates, commit shape),
  not the parent's session context.
- The parent re-verifies every gate against real output — child self-reports
  are claims, not evidence.
