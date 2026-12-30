# Unit Distillation

The content rules for one distilled unit — a chapter, a topic, a
directory — applied by both shapes `references/learn.md` selects, distilled from
`virgiliojr94/book-to-skill` at snapshot `9baabde`. Read it at the
distill step, before the first unit is written. The large-source file
layout is `references/knowledge-base.md`; this file owns only what goes
inside a unit.

## What a unit keeps

- Distill structure, not summary. A unit is a toolkit, not a recap: named
  frameworks with their application, actionable principles, techniques as
  steps, anti-patterns with the reason they fail.
- Preserve the author's precision. "The 5 Whys" is not "ask why multiple
  times"; frameworks are named for a reason, so keep the exact formulation.
- Write in practitioner voice: "Use X when Y", never "The book explains
  X".
- Density over completeness: a 1,000-token unit beats a 10,000-token
  excerpt. Bullet-dense, roughly 100 to 150 lines per file; a unit that
  outgrows that splits by subtopic.
- Copy commands, flags, paths, and API names verbatim from the source. A
  detail you did not see in the source does not go in — a plausible flag
  is a bug the evals cannot catch.
- Close each unit with its connections: the chapters it relates to and
  the outside concepts it links to, so the index has edges to follow.

## Unit skeleton

Sections in order, each omitted when the unit has nothing for it: Core
Idea, the one thing the unit teaches; Frameworks Introduced with exact
name, when to use, and how; Key Concepts, the five to ten terms worth a
definition; two to four Mental Models as "Use X when Y"; Anti-patterns;
Code Examples and Reference Tables for technical sources, syntax exact;
Worked Example at study depth only; Key Takeaways, three to seven a
practitioner must remember; Connects To.

A worked example is reconstructed compactly from the unit's own text — a
sample document, a dialogue, a filled template, a before and after — never
a long raw passage.

## Grounding rule

- Worked examples and framework names come from the unit text you read,
  never from memory or from outside its span. A famous case the book does
  not tell is an import.
- Counts must match both the source's wording and the list you enumerate.
- If a unit has no worked example in its text, say so in its Core Idea,
  omit the section, and land below the budget rather than pad.

## Fidelity gate

Before reporting a knowledge-base skill done, check each specific claim
against its unit's span in the source: record every proper noun,
framework name, and count-carrying phrase a unit asserts, and confirm each
term appears in the source pages that unit covers. Fix a finding against
the source text; never edit the record to hide one.

The gate is lexical, and its limits are the point: one matching term
passes a claim, a claim that reverses the source passes when it reuses
the source's words, a term on the same page outside the unit's lines
counts as support, and a correct paraphrase with no matching term fails.
It narrows what a human review must catch; it does not replace it.

## Synthesis line

- The output is structured notes about the source, not a copy: no verbatim
  passage beyond a short quoted phrase. That is both the quality bar and
  the copyright line.
- Upstream prose vendored verbatim follows the vendored-import rule in
  `sks-edit` `references/skill.md` instead of this procedure.

## Claims about the result

Label every number in the report — measured, verified by inspection,
estimate, or not claimed — and pin it to the snapshot it was taken at. A
ratio without its denominator's assumption is not a result: upstream's 24×
and 35× savings compare a measured book size against an assumed 5,000
token resident core, so they are estimates of size, not of billed cost,
and answer accuracy is not measured at all.

## Requirements inside a unit

- The requirements parsed from the request decide emphasis in every unit:
  a "focus on auth, skip the deprecated endpoints" request trims the auth
  unit's rivals and drops the deprecated material from every file.
- A requirement that contradicts the source is a stated choice in the
  report, never a silent omission.

## Read-back

- Read one unit, write its file, read the file back, then move to the
  next. Writing before reading the next unit keeps the corpus out of
  context and gives every file a read-back against its source section.
