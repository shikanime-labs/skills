# Design Loop

## Contents

- [Surface Archetypes](#surface-archetypes)
- [Taste Directions](#taste-directions)
- [Token Extraction](#token-extraction)
- [Consistency Audit](#consistency-audit)
- [Redesign Protocol](#redesign-protocol)
- [Evidence And Content States](#evidence-and-content-states)
- [Screenshot Checklist](#screenshot-checklist)
- [DESIGN.md Template](#designmd-template)
Read this when the harness lacks `claude-design`, `popular-web-designs`, or
`design-md`, when the surface archetype or direction is unclear, or when
auditing an existing codebase for visual consistency.

## Surface Archetypes

Name the archetype before any visual token. The job decides the layout.

| Archetype | User job | Composition rule |
| --- | --- | --- |
| Monitor | Watch state change | Dense rows, sparklines, status pills, no hero |
| Operate | Act on a queue | List plus detail, bulk actions, keyboard paths |
| Compare | Choose between options | Matrix, sticky headers, one differentiator per row |
| Configure | Set up a system | Progressive disclosure, one section per step |
| Decide/Learn | Evaluate a claim | Narrative plus proof, hero allowed, one CTA |
| Explore | Browse a space | Search, filters, card grid, generous imagery |
| Command/Inspect | Drive a tool | Monospace, keyboard-first, output density |

If a proposed layout is a hero plus three cards on a Monitor, Operate, or
Compare surface, the archetype is wrong or the layout is.

## Taste Directions

Use one direction. Do not blend three.

| Direction | DNA | Fits |
| --- | --- | --- |
| Build | 70%+ whitespace, 200-600 weight shifts, one accent | Product, developer, premium utility |
| Editorial | Serif display, asymmetric grid, rules | Writing, research, culture |
| Technical | Dense grid, mono labels, visible structure | Dashboards, tooling, infrastructure |
| Friendly | Rounded shapes, candy palette, sticker energy | Community, creators, consumer |
| Luxury | Muted palette, large imagery, wide tracking | Commerce, hospitality, portfolio |
| Brutalist | Raw borders, high contrast, no radius | Culture, events, statement pages |

## Token Extraction

When the user gives a reference, extract these before writing CSS:

- Palette: canvas, surface, ink, muted, accent, success, warning, danger.
- Type: display family, body family, scale ratio, weights, tracking.
- Spacing: base unit, section rhythm, density.
- Radii: control, card, pill.
- Elevation: border, shadow, blur.
- Motion: duration, easing, reduced-motion fallback.
- Density: rows per viewport or cards per row.

Write the tokens as a table in `DESIGN.md`; the implementation imports them.

When the subject is an existing codebase, scan the stylesheets, theme files,
and component sources for the same token list and record what exists before
proposing what changes. Ad-hoc hex values and arbitrary spacing are findings,
not a system.

## Consistency Audit

Audit an existing codebase instead of designing a new surface — before a
redesign, on a styling PR, or when the UI reads "off" but nothing names it.
Score each dimension 0-10, with concrete examples and a fix at file:line:

| Dimension | The question |
| --- | --- |
| Color consistency | The declared palette, or ad-hoc hex values? |
| Typography hierarchy | A clear h1 > h2 > h3 > body > caption? |
| Spacing rhythm | One scale (4/8/16) or arbitrary values? |
| Component consistency | Do similar elements look similar? |
| Responsive behavior | Fluid, or broken at breakpoints? |
| Dark mode | Complete, or half-done? |
| Animation | Purposeful or gratuitous? |
| Accessibility | Contrast ratios, focus states, touch targets |
| Information density | Cluttered or clean? |
| Polish | Hover, transitions, loading, and empty states? |

The audit is read-only: findings, scores, and fixes — no redesign until the
audit is reported. Its lowest scores name the redesign's biggest source of
mediocrity.

## Redesign Protocol

1. **Preservation boundary.** Name the identity elements that must survive:
   logo, wordmark, signature color, mascot, copy voice, navigation model.
2. **Transformation mode.** Choose one:
   - `Refinement`: same layout, better tokens and spacing.
   - `Layout Restructure`: new composition, same content and identity.
   - `Full Redesign`: new composition and visual language.
3. **Biggest source of mediocrity.** Name one: weak hierarchy, generic
   palette, card soup, no product evidence, unclear CTA, or noisy density.
4. **Before/after.** Keep one before screenshot and one after screenshot at
   the same viewport; compare them in the final report.

Do not recolor a layout that fails its archetype. Do not rebuild a layout
that only needs token discipline.

## Evidence And Content States

Record the product surface, the user's job, the primary action, the
hierarchy, and the target viewports before building, and make them
checkable — a palette alone is not evidence. When external research is
unnecessary or unavailable, use local product references.

For each content state, record its trigger, its visible feedback, and its
safe next action:

| State | Check |
| --- | --- |
| Loading | Stable structure and progress; cancellation where supported |
| Empty | Explain missing data and offer a useful next action |
| Error | Specific failure and a recovery path |
| Partial | Show available data and clearly mark unavailable portions |
| Success | Confirm completion and show the next action or an undo |
| Permission | Explain the access boundary and a safe request/return path |

Record a reason when a state does not apply. Unavailable test access is an
untested state, not a reason to mark it not applicable.

## Screenshot Checklist

Capture at least:

- 1440 desktop and 390 mobile.
- Light and dark, or the product's supported themes.
- Every content state from the contract above, on data surfaces.
- The primary interaction after hover, focus, and active.
- The locales the product ships, when copy length can break layout.

Inspect for overlap, clipping, horizontal scroll, contrast, focus rings,
truncation, and inconsistent radii. Read the images; a DOM snapshot is not a
visual check.

## DESIGN.md Template

```markdown
# Design

## Direction

One paragraph: surface archetype, named direction, and the user job.

## Tokens

| Token | Value | Use |
| --- | --- | --- |
| `--canvas` |  | Page background |
| `--surface` |  | Cards and panels |
| `--ink` |  | Primary text |
| `--muted` |  | Secondary text |
| `--accent` |  | Primary action |
| `--radius` |  | Controls and cards |

## Type

Display, body, scale, weights, and tracking.

## Components

The real component layer and the theme entry point.

## Rules

What must not change, and the one distinctive choice this design owns.
```
