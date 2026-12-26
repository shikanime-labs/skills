# Evolution Loop

The four-phase loop (Sense, Decide, Act, Measure) driving
`sks-evolve`: signal sources, the one-signal-one-action mapping,
width-vs-depth recursion, fitness scoring, parity rules, and the
multi-judge panel. Read before running a cycle; the body carries
the cycle procedure and its stops.

## The loop

```mermaid
graph LR
    S[Sense] --> D[Decide] --> A[Act] --> M[Measure] --> S
```

1. **Sense** — mine recorded experience for evolution signals: memory
   entries, session history, correction traces, repeated pitfalls, token-cost
   observations, eval failures — the results skills produced in the wild
   (retrospective what following each skill actually yielded: landed commits,
   PR bodies, defects that recurred despite the rule; every gap between
   prescribed and produced is a signal) — and, equally, external sources: an
   upstream release or fix, a paper's model, a sibling catalog's convention.
   Signals are the mutation source. Read-only:
   never edit memories or sessions to make a signal go away.
2. **Decide** — select the next evolution autonomously. One signal maps to one
   action: author a new skill (`sks-edit` `references/skill.md`), curate an
   existing skill or profile (`sks-curate`), run a batch catalog/profile
   refresh (`sks-curate` whole-catalog pass), author a profile distribution (`sks-curate`),
   update memory, conventions (`AGENTS.md`), cron, harness, or config by their
   own update rules, or fan out independent targets (`sks-delegate`,
   `sks-task`, `sks-swarm`). Token efficiency is a first-class selection
   pressure: a change is worth landing only when it measurably reduces load
   cost or failure rate. Recursion has two shapes: width — fan out k
   candidates in parallel (`sks-task`) and compose from the shared pool; depth
   — chain k refine steps carrying accumulated evidence. Choose width to
   explore, depth to refine.

## Signal quality

A signal is a pattern, not a narration. Before a harvest entry enters the
backlog it carries three parts: the root cause (the mechanism behind the
event, not the symptom), a transferable rule ('next time I see [signal], I
will [action]'), and a recognizable signal — the observable that tells you
the pattern is active. An entry that only narrates the event carries no
action and does not rank. When the harvest is large, rank failure and
correction traces above success narration: a costly failure teaches more
than a first-try success.

Two filters apply before ranking:

- **Dedup:** the same root cause under a new symptom merges into the
  existing entry as another example; a new root cause earns a new entry.
  Search existing records for the root cause's keywords before writing.
- **Confidence and scope:** weight each learned behavior by how it was
  earned — repeated observation and uncorrected application raise it,
  explicit correction or contradicting evidence lowers it; tentative
  signals are suggestions, high-confidence ones act. Scope a lesson to the
  project it was learned in — language, framework, and file-layout
  conventions are project-local — and promote a pattern to the shared
  substrate only when the same rule appears in two or more projects.
  Unscoped harvesting is how one project's conventions contaminate
  another's.

A separate promotion question: a principle recurring across two or more
skills earns extraction out of the skills and into a shared rule file — but
only when it is actionable as 'do X' / 'don't do Y' (not 'X matters'), names
what breaks if it is ignored, and is not already covered by the existing rule
text, even in different words. A principle seen in one skill stays in that
skill.

## Act and measure

3. **Act** — execute through the delegated skill; never hand-write the product
   here. Absorb externals where they beat internals (an upstream fix, a
   paper's model). Each candidate change is one variation.
4. **Measure** — score fitness: token cost delta, failure-rate delta, eval
   deltas. Selection keeps what measurably improved; the fitness results
   re-rank the signal backlog for the next cycle. Judge parity (judge,
   report, and run share executor, model, and seed): baseline and candidate
   are graded under identical conditions — same assertion set, same model,
   same harness — or the delta is void. Post the flip diff, not just the
   totals; a true-to-false flip is a regression.

## Multi-judge panel

For judgment-laden changes (wording, structure,
curations), optionally widen the judge: fan out one `sks-adversarial` sandbox
per (agent CLI, model) pair via `sks-task` — claude-code, codex, and hermes
hosting different vendors' models (Opus, GPT, GLM, DeepSeek, Qwen) — each
returning an independent keep/revert verdict on the same diff. Diversity must be
vendor- or harness-deep: N instances of one model are one judge, not a panel.
Judges are provenance-blind: hand them the artifacts without the originating
harness, and picking the base output is a valid outcome. Record the verdicts
(majority + strongest dissent) in the issue comment beside the numbers; a
majority revert overrides favorable self-measurement.
