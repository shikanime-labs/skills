---
name: sks-coherence
description:
  "Use when a change touches a system mid-migration or adds a second
  way to do something: inventory coexisting paradigms, finish open
  migrations, and recohere instead of patching around decoherence."
version: 0.1.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - architecture
      - tech-debt
      - review
    related_skills:
      - sks-review
      - sks-plan
      - sks-edit
      - sks-curate
      - sks-issue
platforms:
  - linux
  - macos
  - windows
---

# Decoherence Trap

Decoherence is the accumulation of locally valid but mutually
incompatible or redundant models inside a system, such that the
cost of change is dominated by translating among those models and
preventing unintended side-effects. It is what happens when slop
drowns out the signal: every individual patch is defensible and
the whole becomes unnavigable.

Decoherence grows with **change**, not time, and it grows faster
the more decoherent the system already is. Distilled from Maevyn's
essay [The Decoherence Trap](https://maevyn.codes/decoherence);
read `references/decoherence.md` when arguing a recohesion
investment up-chain or when the concept needs its full grounding.

## When to Use

- A change lands on a system mid-transition: two or more paradigms
  coexist in the blast radius.
- A proposed change introduces a new way to do something the
  system already does.
- A review keeps concluding "works locally, ugly globally".
- Change cost is dominated by tracing interactions rather than
  solving the problem.

Don't use for: ordinary feature work on a coherent system, or
debt that is plain wear-and-tear or a straightforward upgrade —
the three debts are distinguished in the reference.

## Procedure

1. **Inventory the paradigms in the blast radius.** List every
   coexisting model for the concern being touched (async styles,
   config layers, data-access paths, runner images). Count call
   sites per paradigm (`grep -rn "<idiom>" | wc -l`). Done when
   every paradigm has a name and a rough share.
2. **Classify the change.** One label: *recohering* (removes a
   paradigm), *neutral* (extends the dominant paradigm), or
   *decohering* (adds a paradigm or deepens a minority patch).
   Done when the change carries exactly one label.
3. **Rewrite decohering changes into one of two forms.** Either
   extend the dominant paradigm, or finish the migration so the
   minority model disappears in this change. Done when the diff
   adds no new way to do something already done.
4. **Keep a migration ledger.** While a transition is open, record
   the remaining old-paradigm call sites (the step-1 counts) in
   the issue body via `sks-issue` and set a finish line. Never
   start a second transition while the first is open. Done when
   the ledger number is written down and moves.
5. **Leave the maze shorter.** If a compat shim, bridge, or
   hand-crafted patch sits inside the blast radius, remove it in
   the same change. Done when the step-1 counts are no worse and
   one patch fewer exists.
6. **Under pressure, shrink scope, never analysis.** When a
   deadline squeezes the work, cut the change size instead of
   stopping the trace early. Done when every shipped change
   carries the full trace or is deferred.

## Pitfalls

- **Decoherence does not heal with age.** A system frozen for ten
  years is exactly as decoherent as you left it; only change
  moves the needle, in either direction.
- **Patch-as-they-break is the seductive worst strategy.** It
  amortizes cost and feels free, but every hand-crafted joint is
  a new expert-only exception. Choose big-bang or batched and
  finish the transition.
- **Pressure makes experts stop earlier, not faster.** The sloppy
  join is the sound of analysis being cut: it lowers the quality
  of this change and raises the cost of the next one.
- **Over-coherence is also slow.** The sweet spot keeps a little
  jitter; enforcing perfect uniformity on every node costs
  throughput without buying safety.
- **More code is not more finished work.** Agent-heavy teams ship
  roughly 30% more code with flat finished work, 49% longer
  reviews, and about twice the rework (evidence in the
  reference). Volume is a decoherence signal, not progress.
- **A locally good patch can change the global answer.** Every
  joint interacts with the whole system (pressure, capacity,
  invariants); trace before assuming the patch is contained.

## Verification

```bash
# paradigm share before/after the change, per concern
grep -rn "<old_paradigm>" src/ | wc -l
grep -rn "<dominant_paradigm>" src/ | wc -l
# the change set adds no third way
git diff origin/main..HEAD | grep -c "<new_paradigm_marker>"
```

Done when: no new paradigm appears in the blast radius, the
migration ledger counted down, and every shipped change kept its
full trace.

## See also

- `sks-review` — the review lens where decohering changes surface.
- `sks-plan` — milestones budget finish lines for open migrations.
- `sks-edit` — authoring conventions per language family.
- `sks-curate` — the same recohesion discipline applied to skills.
