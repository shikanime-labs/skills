---
name: sks-humanize
description: >-
  Use when prose reads as AI output — strip the tells and restore a human voice.
version: 0.1.1
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-edit
  hermes:
    tags:
      - writing
      - editing
      - voice
      - anti-ai-slop
    related_skills:
      - sks-edit
      - sks-comment
      - sks-pr
      - sks-harness
platforms:
  - linux
  - macos
  - windows
---

# Natural Voice

Remove the signs of AI-generated text from voice-led prose and restore
a human voice. The tells exist because a language model picks the
statistically likely completion, so the same patterns show up
everywhere: inflated significance, formulaic structure, uniform rhythm.

This skill splits scope with `sks-edit`: that skill owns sentence
content under STE, and its AI-tells step carries the content and
language tell lists — inflated significance, promotional language,
weasel attribution, negative parallelism, superficial -ing clauses,
chat artifacts, reassurance kickers, opener tics. This skill owns the
voice plane: calibration, style, and rhythm, plus the self-audit. Do
not apply STE and this skill to the same passage.

## When to Use

- Rewrite a draft — release notes, blog post, docs intro, announcement,
  summary — so it does not read as LLM output.
- The user asks to humanize, de-slop, or de-AI text.
- Review prose for AI tells before publishing.
- Match the author's voice in text you produce, given a sample.

Not for procedural instructions, runbooks, or error messages: those
belong to `sks-edit` under STE rules. Not for code: comments obey
`sks-edit` `references/text.md`.

## Procedure

1. Calibrate the voice first when a sample exists. Read the sample
   and note sentence-length rhythm, word-choice register, punctuation
   habits, and transition style. Swap the sample's patterns in: short
   sentences stay short, casual words stay casual. No sample: use a
   plain direct voice.
2. Run the tell pass. Apply `sks-edit` `references/text.md` step 4, Remove the
   AI tells, and the vocabulary step's filler substitutions. In this skill's
   lane sit the style tells: em dashes become commas, periods, or parentheses;
   mechanical boldface drops to first use or nothing; headings are sentence
   case; decorative emojis and curly quotes go.
3. Fix the rhythm tells. Drop forced metaphors, punchy fragment
   kickers, rhetorical questions answered immediately, and a uniform
   sentence length that survives every other fix.
4. Restore voice. Vary sentence length. Report the facts, then
   react to them. Use first person where it fits and name the feeling
   instead of writing concerning. Keep a concrete tangent when it
   earns its place.
5. Run the self-audit. Reread the draft asking what still reads as
   AI-generated, fix every answer, then deliver the rewrite. Never
   overwrite silently: show the changed sections.

Each step is done when its tells are gone from the draft and the
self-audit pass has run on the final version.

## Pitfalls

- **Clean but voiceless is still a tell.** Uniform sentence length, no
  opinions, and no first person read as AI even with zero vocabulary
  tells. Vary rhythm and take a position.
- **Stripping into telegraph style.** De-slopping is not shortening.
  Subjectless fragments read as showmanship. Write full sentences with
  varied length.
- **Erasing the author instead of the machine.** A sample's tics and
  tangents are voice, not slop. Keep them; strip the statistically
  likely phrasing.
- **Touching the untouchables.** Code, commands, quoted errors, and
  identifiers stay byte-identical to the source, same as in
  `sks-edit`.

## Verification

- No inflated significance, promotional language, chat wrappers, or
  reassurance kickers remain; `sks-edit` `references/text.md` step 4 lists the
  full set.
- Sentence lengths vary and every sentence carries a subject and verb.
- Voice-sample patterns are present when a sample was given.
- Code, quotes, and identifiers are byte-identical to the source.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-edit` `references/text.md` — STE rules and the AI-tells step this
  skill routes through.
- `sks-edit` `references/github-text.md` — prose mechanics for GitHub
  surfaces.
- `sks-pr`, `sks-comment` — the GitHub surfaces where this prose ships.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-task` for the ledger toolset of the harness in use.
