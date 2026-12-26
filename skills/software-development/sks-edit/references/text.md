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

`sks-edit` `references/github-text.md` owns prose mechanics for GitHub text:
line wrapping, `@` escaping, body transport. This skill owns sentence content.
Both apply when drafting a commit, issue, or PR body; `sks-comment` owns the
comment mechanism on those surfaces and routes comment sentence content here.

This skill is the base of the `skills/software-development/` authoring
family: the shared write references live here — the comment bar, prose
caps, org map, and family entry points all in `references/text.md`.
Sibling skills point at them as `sks-edit` references/<file>.md.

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

- `sks-edit` `references/github-text.md` — prose mechanics for GitHub text.
- `sks-commit`, `sks-pr`, `sks-issue` — the surfaces this style feeds.
- `sks-doc` — repo-wiki workflow that carries the
final text.

## Comment Policy

Zero code comments by default. Structure — a subfunction, a named
intermediate, a type — explains the code; prose in the diff is a defect
until it passes this bar.

## Bar (applies to every comment the change adds)

A comment is allowed ONLY when it names a fact UNREACHABLE from the
repository — no reading of the code, the types, or the repo could
recover it in about a minute. The passing classes are closed:

1. **Workaround trick** — the code looks wrong because an external
   system forces it (a kernel quirk, a library bug worked around, an
   ordering the protocol demands). The comment names the external
   fact and, when known, its upstream reference.
2. **Algorithm source** — the code implements a named algorithm or a
   derivation a reader cannot re-derive from the code alone. The
   comment carries the citation, never the tutorial.
3. **External service error quirk** — an API returns a documented-but-
   absurd shape or code that the handling must match.
4. **Non-obvious invariant** — a constraint that holds for reasons
   outside this function and whose violation is not visible at the
   call site.

Everything else FAILS. A comment that labels, summarizes, sections,
restates the line beneath it, or narrates the change is deleted — the
commit body carries the narration.

## Refactor-first ladder

Before a comment is written, in order:

1. Extract a subfunction named for the intent.
2. Bind a named intermediate.
3. Encode the contract in a type.
4. Only then, if the fact is still unreachable, write the comment —
   one line, it names the fact and nothing else.

The subfunction and the named intermediate are the default vehicle;
the comment is the residual for what structure cannot carry.

## Commit body over comment

Explanation of an atomic change lives in the commit body — what the
change does and why — never as comments distributed through the diff.
When a reviewer needs context, the commit message is the support
surface; the diff stays prose-free.

## Prose caps

Every text artifact the edit produces is capped. These are hard
limits, not guidance:

| Artifact | Cap |
| --- | --- |
| Allowed comment | 1 line |
| Commit subject | 72 bytes |
| Commit body | 10 lines |
| PR body | 30 lines |
| Issue body | 30 lines |
| Reply / follow-up comment | 5 lines |
| Review finding (per finding) | 3 lines |
| Summary / report per unit | 10 lines |

One line means one sentence naming the unreachable fact. Exceeding a
cap means the content belongs in a linked artifact (issue, reference
doc), not inline.

## Review enforcement

- Enumerate added comment lines across EVERY file type the diff touches,
  deriving the comment syntax per extension:
  `git diff origin/main...HEAD -U0 | grep '^+' | grep -E '//|#|--|/\*|<!--'`
  over the whole diff — `.sql`, templates and shell included. A pass
  scoped to `.ts` paths leaves SQL and template comments standing, and
  each one is read as a claim about behaviour: check it against the code
  it describes before keeping it. Every hit must pass the bar above or
  die.
- A `ponytail:` corner-cut comment (ceiling + upgrade path) is class 4
  plus the `ponytail:` prefix; it stays one line.
- Verdicts cite the failing class or the passing class number.

## Shikanime Org Conventions

Org map for the `skills/software-development/` authoring skills, shared via
this base skill (`sks-edit`) when operating in a shikanime org repo.
Concrete repos live at `~/Source/Repos/github.com/shikanime-labs/<repo>` (see
`sks-harness` for the ecosystem map).

## Commit conventions

Commits carry the Automata co-author trailer
`Co-authored-by: Automata <automata@shikanime.studio>` (`sks-commit`).

## Paths

- Fleet-config repo: `shikanime-labs/machines`
- Render repo: `shikanime-labs/manifests`
- All org checkouts: `~/Source/Repos/github.com/shikanime-labs/<repo>`

## Family entry points under `skills/software-development/`

| Family | Skill | Extra reference |
| --- | --- | --- |
| TypeScript | `sks-edit` | console TS surface: `sks-edit` references/ts.md |
| Nix | `sks-edit` | fleet shapes: `sks-edit` references/nix.md |
| Skill creation | `sks-edit` | — |
| sops secrets | `sks-edit` | Flux manifests: `sks-edit` references/sops-secrets.md |
| Kubernetes manifests | `sks-edit` | live cross-check: `sks-edit` references/kubernetes-manifests.md |
| Plain English | `sks-edit` | — |
| GitHub text | `sks-edit` | fallback shapes: `sks-edit` references/github-text.md |

Load this file when a write-phase change touches a shikanime org repo and you
need the concrete repo names, paths, or the family-to-skill routing.

- Working doctrine: long-term solutions over short-term fixes — fix the root
  cause, never land a tactical patch that accrues debt. No hard SLA
  constraints: correctness and durability outrank turnaround time; take the
  time to do it properly.
