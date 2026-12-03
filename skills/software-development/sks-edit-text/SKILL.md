---
name: sks-edit-text
description:
  "Use when writing or revising technical English — docs, runbooks, commits,
  PR and issue bodies, error messages — under ASD-STE100 Simplified Technical
  English rules."
version: 0.2.3
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - writing
      - documentation
      - asd-ste100
    related_skills:
      - sks-humanize
      - sks-comment
      - sks-edit-github-text
      - sks-commit
      - sks-pr
      - sks-issue
      - sks-context
platforms:
  - linux
  - macos
  - windows
---

# Plain English

Write technical English under ASD-STE100 Simplified Technical English. STE
is the controlled language that aerospace and defense manufacturers use for
maintenance documentation: 53 writing rules in 9 sections, built so a tired
non-native reader cannot misread an instruction on the first pass. The same
rules strip the usual signs of AI-generated text: long sentences, synonym
rotation, hedges, filler, decorative clauses.

The official dictionary holds about 900 approved words, each with one
meaning and one part of speech. ASD copyrights it; the standard itself is a
free download at asd-ste100.org. The mechanics below apply without the
dictionary: one word, one meaning, one part of speech.

`sks-edit-github-text` SKILL.md owns prose mechanics for GitHub text:
line
wrapping, `@` escaping, body transport. This skill owns sentence content.
Both apply when drafting a commit, issue, or PR body; `sks-comment` owns
the comment mechanism on those surfaces and routes comment sentence
content here.

This skill is the base of the `skills/software-development/` authoring
family: the shared write references live here — `references/comment-policy.md`
(comment bar and prose caps) and `references/shikanime.md` (org map and
family entry points). Sibling skills point at them as `sks-edit-text`
references/<file>.md.

## When to Use

- Write or revise any of: documentation, runbooks, commit messages, PR and
  issue bodies, error messages, agent-facing instructions.
- The user names STE, ASD-STE100, Simplified Technical English, or asks for
  a compliance check.
- Check existing text for STE compliance instead of rewriting it.

Not for marketing copy, blog voice, or brand writing: STE deletes
persuasion by design. Say so and offer it for the docs instead; the
voice-led rewrite itself routes to `sks-humanize`.

Two modes:

| Mode | When | What you apply |
| ---- | ---- | -------------- |
| Pragmatic, the default | Clear text is the goal | All structural rules; domain vocabulary stays |
| Strict | The user names STE or compliance | Structural rules plus full vocabulary discipline |

In strict mode, state that full compliance needs the official dictionary.

## Procedure

1. **Classify each passage.** Procedural text tells the reader what to do.
   Descriptive text explains what a thing is or does. Every rule below
   depends on the class. Do not mix the two in one passage.

   | | Procedural | Descriptive |
   | --- | --- | --- |
   | Verb form | Imperative | Simple present, past, future |
   | Sentence limit | 20 words | 25 words |
   | Unit rule | One instruction per sentence | One topic per paragraph |

2. **Fix the vocabulary before drafting.** One concept, one word, through
   the whole document.

   - One name per item. Do not call it config here and settings there.
   - One check verb. The dictionary rejects check, verify, confirm, and
     ensure as verbs. Strict mode uses `make sure that`.
   - Modal ladder: a requirement is must. may, might, and could for
     possibility become can. would becomes an if sentence. A bare should
     is deleted or restated as fact. Models read should as optional.
   - One verb per action: compress the file, not perform compression of
     the file. No phrasal verbs: set up becomes install or configure.
   - Domain nouns and verbs are legal technical words: webhook, commit,
     deploy, merge. Do not verb a noun or noun a verb: send the event to
     the webhook, never webhook the event.
   - American spelling.
   - Replace the usual filler before rewriting: leverage and utilize
     become use, in order to becomes to, prior to becomes before,
     enables you to becomes you can, due to the fact that becomes
     because. A word that carries no fact — robust, powerful,
     comprehensive, seamlessly, it is worth noting that — is deleted,
     not replaced. Keep the word when the domain uses it as a technical
     term, as in robust mutex. Gracefully handles becomes a statement
     of what the thing does: retries three times, then stops. out of
     the box becomes with no extra configuration, under the hood
     becomes internally, e.g. becomes for example.

3. **Apply the structural rules.**

   - Sentences are short. One instruction per sentence. Keep articles and
     the conjunction that. No contractions: complete grammar, not
     telegraph style.
   - A condition goes before its command, divided by a comma: If the
     build fails, read the log.
   - Permitted verb forms: infinitive, imperative, simple present, simple
     past, simple future, past participle as adjective. No present
     perfect or past perfect: the migration is complete, never has
     completed. An -ing form is legal only inside a technical noun.
   - Active voice for procedures. Passive is legal in descriptive text
     only when the actor is unknown.
   - A noun cluster is at most three words. Break longer chains with of,
     on, in, or for.
   - No semicolons. Write two sentences.
   - No parentheses in authored prose. An aside becomes its own sentence,
     before or after the statement it qualifies. Parentheses stay legal
     inside code spans and fenced blocks, and inside quoted text quoted
     verbatim.
   - One topic per paragraph, at most six sentences. Use a vertical list
     for sequences, conditions, and enumerations.
   - Warnings lead: risk-level word first, then the command, then the
     risk. CAUTION: Do not use the `--force` flag against production.
     The flag deletes rows that do not match the source.

4. **Remove the AI tells before delivery.** These patterns mark text
   as machine-written; each fix states the fact instead.

   - Inflated significance and promotion: serves as, testament,
     pivotal, underscores its importance, vibrant, boasts, nestled.
     Write what the thing is with is and has.
   - Weasel attribution: experts argue, industry reports. Cite one
     source or drop the claim.
   - Negative parallelism: not only X but Y becomes one statement. A
     forced triad keeps its one or two real items.
   - Superficial -ing clauses: highlighting, reflecting, showcasing.
     State the fact plainly.
   - Chat artifacts: I hope this helps, let me know, compliments for
     the reader. Delete them. A conditional instruction keeps its
     request: If the build fails, let me know stays.
   - Reassurance kickers: and that's okay. Make the point and stop.
   - Opener tics: So, Look, Interestingly, Crucially. Start with the
     substance.
   - A generic positive ending becomes the concrete next fact.

5. **Leave the untouchables exact**, even when they break vocabulary
   rules: code, inline code, identifiers, commands, flags, file paths,
   quoted errors and log lines, product names, config keys. In word
   counts, quoted text, numbers with units, identifiers, and hyphenated
   words each count as one word, so a long flag does not blow the
   sentence budget.

6. **Run the self-check before delivery.**

   - Count words in the longest sentences. Split anything over the
     class limit.
   - Search for contractions, has been, have been, should, semicolons,
     and -ing verbs after a comma.
   - Search for every if and when. Each opens its sentence, before the
     command.
   - Search for the check verbs you did not pick in step 2.
   - Search for the tell vocabulary from step 4: serves as, boasts,
     not only, I hope this helps.

Each step is done when its artifact sits in the draft: the classification
marked, the vocabulary fixed, the rules applied, the untouchables verified,
the self-check findings fixed.

## Pitfalls

- **Citing rule numbers from memory.** The numbering is unintuitive and
  models invent it. Report a violation as the offending text plus a
  compliant rewrite, or cite only numbers this body states.
- **Synonym rotation.** A second word for the same concept reads as
  richness and costs the reader a mapping. One concept, one word.
- **Telegraph style.** Dropping articles to shorten a sentence creates
  ambiguity; the standard rejects it explicitly. Short sentences, full
  grammar.
- **Burying the instruction.** An instruction after two explanation
  clauses is a misread waiting to happen. Condition first, then the
  command.
- **Treating the dictionary as required.** The mechanics apply without
  it. Only a strict compliance claim needs the official download.

## Verification

- Every procedure sentence is imperative, at most 20 words, and leads
  conditions first.
- No semicolons, no contractions, no present perfect, no parentheses in
  the final text.
- One word per concept across the whole document.
- Code, commands, and quoted errors are byte-identical to the source.

## See also

- `sks-edit-github-text` SKILL.md — prose mechanics for GitHub text.
- `sks-commit`, `sks-pr`, `sks-issue` — the surfaces this style feeds.
- `sks-doc` — repo-wiki workflow that carries the
final text.
