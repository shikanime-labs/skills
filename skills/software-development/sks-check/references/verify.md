# Topic Verification

`scripts/verify_topic.py` is the verification procedure every
knowledge-base topic ships behind. Run it before shipping a topic
change:

```bash
python3 scripts/verify_topic.py <topic> [--base <rev>] [--skill <path>]
```

The default target skill is `sks-edit`; `--skill` points the same
procedure at any knowledge-base skill laid out as
`references/<topic>.md` plus `evals/<topic>.json`.

## Stages

1. **rumdl** over `references/<topic>.md` (the repo markdown gate).
2. **Deterministic checks** — the eval file parses, names the base
   skill (`skill_name` equals the frontmatter `name`, which equals
   the directory), carries unique ids with non-empty
   prompt/expected_output/assertions, and every unattributed
   own-skill `` `references|scripts|evals/...` `` pointer in the
   topic file resolves on disk. Pointers attributed to another
   skill are that skill's own check.
3. **Contrastive probe** (only with `--base <rev>`) — the topic
   body at that revision against the current body over the topic's
   assertions; any regression fails the run.

Stage 2 never grades assertion truth — assertions are
judge-graded by design (see `references/probe.md`). The procedure
proves the topic is well-formed and internally pointed; whether
the prose satisfies its assertions stays a judgement call.
