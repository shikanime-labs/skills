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
        },
    ]
)
```

For a read-only measurement leaf the `context` is where the access facts
go, because the child has none of the parent's session and cannot tell a
real refusal from a policy it imagined:

```python
{
    "goal": "Execute leaf <id> of a read-only ledger measurement. Read "
            "<contract path> FIRST and obey every rule in it. You write "
            "nothing to GitHub, no comments, no labels, no closes, no PRs, "
            "no cluster writes, no git push. Input: <leaf path>, <N> "
            "issues: <repo>#<n>, .... Give every open box one verdict. "
            "Create <out path> with an empty issues list before your first "
            "read, then rewrite it after every issue. Your final message "
            "is that path and the count of issues written. Nothing else.",
    "context": "<host facts: which scratch host, which gh identity>; "
              "<verified access facts: which hosts accept ssh, which "
              "kubectl context is namespace-scoped, which host is "
              "unreachable and what its exact error is>; "
              "<what is expected motion, not a finding: a maintenance "
              "someone else is running>; read only, no builds, never print "
              "secret values; keep under <N> tool calls, two reads per box.",
}
```

Name each issue in the `goal` as `owner/repo#number` with its count, and
state the expected issue count in the same sentence as the leaf path — a
count that disagrees with the file is the cheapest possible check that
the child read the right leaf.

## Rules that hold everywhere

- One child per leaf; never bundle two leaves (defeats isolation).
- The child receives the contract (workspace path, unit gates, commit shape),
  not the parent's session context.
- The parent re-verifies every gate against real output — child self-reports
  are claims, not evidence.
