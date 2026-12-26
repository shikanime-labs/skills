---
name: sks-design
description: >-
  Use when designing or redesigning an interface — landing page, app screen,
  dashboard, deck, or report — with a taste anchor, a real component system, and
  screenshot verification.
version: 0.1.3
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: direct
    depends_on: []
  hermes:
    tags:
      - design
      - ui
      - ux
      - frontend
      - visual
      - redesign
    related_skills:
      - sks-adversarial
      - sks-curate
      - sks-dev
      - sks-harness
platforms:
  - linux
  - macos
  - windows
---

# Interface Design

Design is a routed process, not a one-shot generation. This skill fixes the
surface and the taste before it touches color, composes inside the project's
real component system, runs an anti-slop audit, and closes only after
screenshots prove the result.

The heavy design libraries are optional accelerants. When the harness has
`claude-design`, `popular-web-designs`, or `design-md`, load them by name:
`claude-design` for process and critique, `popular-web-designs` for a
matching system, and `design-md` for the token spec. When they are absent,
use `references/design-loop.md` and `references/anti-slop.md` as the
fallback.

Route the surface and the mode before building: a presentation deck reads
`references/deck.md` first — viewport fit, density caps, and the preview
workflow; a polish pass on a working interface reads `references/polish.md`
— the spacing, type, border, shadow, motion, and hit-area mechanics; a
visual-consistency audit runs the audit section of `references/design-loop.md`
against the codebase instead of designing a new surface.

The direction doctrine is part of this skill; no other skill is loaded for
it. Work the direction first, before any token decision:

1. Name the subject, the audience, and the page's single job. When the brief
   leaves the subject open, propose one concrete subject and confirm it with
   the user.
2. Choose one bold aesthetic direction drawn from the subject's industry,
   materials, and vernacular, and take one aesthetic risk only when the
   brief justifies it.
3. Draft the plan: 4-6 named palette values, the typefaces and their roles,
   a layout concept with its alignment, and the principles that make the
   page unique.
4. Review the plan against the brief before building. Revise every part that
   reads like the default for any similar page, and say what changed and
   why.

Where the brief pins a visual direction, follow it exactly.
`references/direction.md` holds the full doctrine: typography, structural
devices, motion, the calibration list of generated-looking defaults, and
writing for interfaces.

## When the agent's own output is mediocre

Treat "the design is meh" as a wiring diagnosis before adding doctrine.
Check three things in this order, each on the profile that produced the
work:

1. Model tier and vision. Read `model.default` from the profile config,
   filtering the read with `grep -v -iE "key|token|secret"`. A flash-tier
   or free model with unconfirmed image input caps every later step.
2. Routing. Count the sessions that wrote a UI file (`.css`, `.scss`,
   `.tsx`, `.jsx`, `.vue`, `.svelte`, `.html`) through `write_file` or
   `patch` with no `skill_view` of a design skill before it. This skill
   routes by its description line alone — the harness has no trigger
   that force-loads a skill — so a request phrased as a feature never
   loads it. The only way to reach the model at the moment of a write is
   a plugin `pre_tool_call` hook returning a block whose message names
   this skill; treat that as a hypothesis to measure, not a fix.
3. Feedback. Count `vision_analyze` calls. Step 6 does not run by
   itself: a profile that never reads a screenshot is designing blind.

A library added to the catalog changes nothing while routing and
feedback stay unwired.

## When to Use

- A new landing page, app screen, dashboard, deck, or report.
- A redesign or restyle: "less corporate", "more playful", "like Ko-fi".
- A design review where the output must be checked against a named direction.
- A visual-consistency audit of an existing UI — before a redesign or on a
  styling PR.
- A polish pass on a working interface that reads flat, cramped, or jumpy.
- Not for backend work, pure refactors, or copy-only edits. Route code work to
  `sks-dev`; route prose to `sks-edit` `references/text.md`.

## Procedure

1. Name the surface archetype. Choose one: Monitor, Operate, Compare,
   Configure, Decide/Learn, Explore, or Command/Inspect. Write one sentence:
   "This is a [archetype] surface because [user job]."
   Monitor surfaces use dense rows, sparklines, and status pills.
   Decide/Learn surfaces can use a hero. Check: the archetype is named
   before any color or type token.

2. Anchor taste. If the user gave a reference, extract 6-10 tokens:
   palette, type pair, spacing scale, radii, elevation, motion, and density.
   If not, offer three named directions from `references/design-loop.md` and
   pick one. Load `claude-design`, `popular-web-designs`, and `design-md`
   when installed. Check: a one-paragraph direction plus a token table
   exists.

3. Choose the project system. Use the real component library and theme
   tokens. Theme Astryx, shadcn, Chakra, or the repo's system; do not build a
   parallel CSS system for primitives. Check: the component imports and theme
   file are named, and no new global CSS re-implements a primitive.

4. Compose before decorating. Lay out one primary action, one reading
   path, and one visual anchor. For a redesign, state what must be preserved,
   choose `Refinement`, `Layout Restructure`, or `Full Redesign`, and name
   the single biggest source of mediocrity. Check: the layout reads in
   grayscale, before color.

5. Run the anti-slop audit. Apply `references/anti-slop.md`: no default
   indigo, no purple-blue hero gradient, no emoji icons, no left-border
   cards, no invented metrics, no filler copy, and no hero plus three cards
   on a non-Decide surface. Fix composition first, then
   color and type, then decoration. Check: zero tells remain in the audit
   table.

6. Verify visually. Run the app and capture 1440 desktop and 390 mobile,
   light and dark. Read the screenshots as images, compare with the brief,
   fix, and recapture; keep each capture with a one-line note of what it
   shows. If the model cannot see images, say so and request a
   screenshot review instead of claiming visual verification. Check: every
   content state in `references/design-loop.md` exists on data surfaces; the
   final pass has no overlap, clipping, or contrast failure.

7. Close the loop. Run build, lint, and test. Write `DESIGN.md` with the
   tokens, type, component layer, and rules. Report the evidence and any
   unverified item in the final response. Check: the build is green,
   `DESIGN.md` exists, and the report names the screenshots and commands.

## Pitfalls

- **Color before surface.** A palette applied to the wrong composition still
  reads wrong; the archetype decides the layout first.
- **Mood-board references.** "Like Stripe" is not a direction. Extract
  tokens, not adjectives.
- **Parallel CSS systems.** A new `hk-*` class layer next to Astryx doubles
  the maintenance and breaks dark mode; theme the real system.
- **Hero plus three cards everywhere.** That pattern is for Decide/Learn
  surfaces only; Monitor, Operate, and Compare surfaces need density.
- **Blind visual claims.** A DOM diff is not a screenshot; do not say
  "verified" without reading the render.
- **Decoration before composition.** Polishing shadows while the reading path
  is broken wastes the pass.
- **Unnecessary direction questions.** If the user gave a reference, extract
  it; ask only when the direction is genuinely open.

## Verification

Done when: build, lint, and test are green, `DESIGN.md` is written, and the
final screenshot pass shows no overlap, clipping, or contrast failure.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-adversarial` — sandbox for a design comparison or a risky restyle.
- `sks-edit` `references/skill.md` — the authoring anatomy this skill follows.
- `sks-curate` — rework pass for an existing skill.
- `sks-dev` — the shipping loop.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-task` for the ledger toolset of the harness in use.
