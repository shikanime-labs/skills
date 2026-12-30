# Delegation Research Fan-Out (`references/refine.md`)

Offloaded from `references/refine.md` step 4. The `research` question kind fans
out AFK: one delegation child per independent fact (`delegate_task` on Hermes;
harness mapping: `sks-task/references/fan-out.md`). Each child is read-only and
never edits product code; it posts only the conclusion as an issue comment — no
finding dumps or reference lists. Durable References move to the body.

## Child contract

Contract for every child:

- `goal` states the precise question + the report-as-comment contract.
- Split each fact into its own task; do NOT pack several questions into one
  goal.
- If it touches the repo, isolate on a `research/<name>` branch per `sks-task`.
- `toolsets: ["web", "terminal"]`.

## Example call

```python
delegate_task(
    tasks=[
        {
            "goal": "Research <fact>: find authoritative source "
            "for <question>. "
            "Read-only; post only the conclusion as a comment (no finding "
            "dumps, no reference lists); do NOT edit code.",
            "context": "Issue <N> in <org>/<repo>; isolate on research/<name> "
            "branch per sks-task if touching repo.",
            "toolsets": ["web", "terminal"],
        },
    ]
)
```
