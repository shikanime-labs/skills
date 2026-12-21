# Harness Delegation Mapping

The fan-out contract is harness-neutral: one child per leaf, the goal carries
the contract, the parent re-verifies every gate. Skill bodies never name the
dispatch primitive; resolve it here.

## Dispatch mapping

| Harness      | Dispatch primitive                                                                                          |
| ------------ | ----------------------------------------------------------------------------------------------------------- |
| Hermes       | `delegate_task(tasks=[…])` — `goal` carries the contract                                                    |
| DSH          | `subagent` / `subagent_fork` (fresh-context child); `spawn_teammate` + `send_message` for durable teammates |
| Claude Code  | Task tool subagent, one task per leaf                                                                       |
| Other        | Any primitive that runs a child agent in its own context and returns a result                               |
| Mistral Vibe | `agents_spawn`, one child per leaf; custom subagents from `~/.vibe/agents/<name>.toml`                      |
| AutoClaw     | a named agent spawned from `agents.list[]`, under the fan-out caps                                          |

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

## Per-harness detail

The (d) section of each `sks-context` mapping file, moved here; the section left
there is a one-line locator back to this file.

### Hermes

Delegation to child agents uses the `delegate_task` toolset: children are
in-process — same session, results return to the parent directly, and the
fan-out dies with the session. The body's delegation-vs-cards rule
decides which of the two to use.

### Mistral Vibe

- Subagents are spawned through the built-in `agents_spawn` tool: the
  model-facing `explore` subagent for read-only exploration, plus custom
  subagents declared as `~/.vibe/agents/<name>.toml` with
  `agent_type = "subagent"`. A subagent runs inside the parent session,
  inherits its hooks, and its turns join the parent's trace; the fan-out
  dies with the session.
- Desktop additionally exposes sessions as first-class objects (start,
  message, archive) through the session tools and the Subagents panel.

### AutoClaw

- `agents.list[]` in `openclaw.json` defines named agents, each with its
  own `workspace` and `model` (observed: `main`, `auto-coder`,
  `auto-designer`, `auto-legal-global`). Spawning a named agent is the
  delegation primitive.
- `agents.list[].subagents.allowAgents` gates who may spawn whom;
  `agents.defaults.subagents` caps the fan-out: `maxConcurrent = 16`,
  `maxChildrenPerAgent = 10`, `runTimeoutSeconds = 1200`.
- Upstream docs: `autoclaw batch tasks.jsonl -y -c 4 --resume` runs swarm
  tasks in parallel with resume support.

### dsh

- `subagent(description, prompt, name?, provider/model?)` spawns a
  fresh-context child that returns its result to the parent;
  `subagent_fork` instead inherits the conversation's completed
  turns (observed). `workflow` scripts large multi-agent fan-outs.
  `send_message` steers a running child or continues a finished
  one; `list_agents` reads the tree (observed).
- The fan-out dies with the session, like any in-process delegation
  (observed). Per `sks-async`'s delegation mapping: one
  fresh-context child per leaf and the goal carries the contract;
  session records carry each child's `delegationDepth`.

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
- Require the out file to exist with an empty list before the first read and
  be rewritten after every item. A child that dies mid-leaf then leaves a
  partial file instead of nothing, and a batch that hits its call cap still
  returns what it measured.
- Give each item one of a fixed verdict vocabulary and require non-empty
  evidence per verdict. An unconstrained child invents verdict words the
  parent then has to reconcile by hand.
- Put VERIFIED environment facts in the contract, not assumptions: which
  hosts accept ssh from the dispatch host, which kubectl context is
  namespace-scoped, which hosts are known unreachable. A child that cannot
  reach a host reports a refusal as environment fact unless the contract
  tells it the truth and demands literal error text.
- State the budget (calls, items) in the contract so the child paces itself.
- Parent: validate every out file against the leaf's membership and the
  vocabulary before counting it. A validator bug here reads as failed
  children — self-test the validator on a known-good and known-bad file
  first.
