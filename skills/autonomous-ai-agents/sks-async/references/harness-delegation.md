# Harness Delegation Mapping

The fan-out contract is harness-neutral: one child per leaf, the goal carries
the contract, the parent re-verifies every gate. Skill bodies never name the
dispatch primitive; resolve it here.

## Dispatch mapping

| Harness     | Dispatch primitive                                              |
| ----------- | --------------------------------------------------------------- |
| Hermes      | `delegate_task(tasks=[…])` — `goal` carries the contract        |
| DSH         | `subagent` / `subagent_fork` (fresh-context child); `spawn_teammate` + `send_message` for durable teammates |
| Claude Code | Task tool subagent, one task per leaf                           |
| Other       | Any primitive that runs a child agent in its own context and returns a result |

### Hermes skeleton

```python
delegate_task(
    tasks=[
        {
            "goal": "Implement <repo>.<unit>: <contract>. Workspace: "
            "../<repo>.<unit>. Gates: <N>. Commit plain-English + "
            "'Co-authored-by: Automata <automata@shikanime.studio>'.",
            "context": "repo <org>/<repo>; rooted at trunk; "
            "one workspace per unit per sks-async.",
            "toolsets": ["terminal", "file"],
        },
    ]
)
```

## Rules that hold everywhere

- One child per leaf; never bundle two leaves (defeats isolation).
- The child receives the contract (workspace path, unit gates, commit shape),
  not the parent's session context.
- The parent re-verifies every gate against real output — child self-reports
  are claims, not evidence.

## Read-only measurement fan-out

When the leaves are measurements rather than code changes, the child's
output is a file, not a commit, and the contract changes shape:

- The child writes ONE out file and nothing else: no GitHub writes, no
  cluster writes, no git push. Name the allowed writes in the goal itself,
  since a child that is told only what to read will decide what to write.
- State the budget (calls, items) in the contract so the child paces itself.
