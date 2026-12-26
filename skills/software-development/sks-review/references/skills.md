# Skills Review

The skills-conformance ledger of the `sks-review` family: when a
diff touches skills, verify the touched skill against the
catalog conventions owned by `sks-edit` (its `## Anatomy
of a Catalog Skill` and `## References Coherence` sections) and,
for the instruction text itself, every applicable `sks-edit` topic
for the touched surface (the prose topic for agent-facing
prose, the GitHub-text topic for GitHub text, the
surface editor where the skill teaches that surface). This skill
links to those owners; it does not restate them.

## When to Use

- The diff touches `skills/<category>/<name>/SKILL.md`, that
  skill's `references/`, `evals/`, or `.skillignore`,
  `.agents/skills/**` in an app repo, or the registration
  manifests (`README.md` catalog table, `skills.json`,
  `package.json`)

Don't use for diffs touching no skill files — the ledger is not
applicable there.

## Procedure

Per touched skill:

1. **Frontmatter.** It parses with every required field (`name`,
   `description`, `version`, `author`, `license: Apache-2.0`,
   `platforms`, `metadata.hermes.tags`,
   `metadata.hermes.related_skills`, `metadata.catalog.role`,
   `metadata.catalog.depends_on`); `name` equals the directory;
   `description` is imperative `Use when …`, at most
   200 characters, quoted when it contains a colon; every
   `related_skills` entry resolves to a skill in this repo. Done
   when each field is present and each entry resolves.
2. **Body shape.** Body order `## When to Use`, `## Procedure`
   (numbered steps, each with a checkable completion criterion),
   `## Pitfalls` (`## Gotchas` is never used), `## Verification`,
   `## See also`; H1 is a Title Case noun phrase of at most three
   words, no punctuation, no em dash, no repeat of the slug. Done
   when the headings appear in that order.
3. **Instruction text.** Procedural sentences are imperative, at
   most 20 words, one instruction per sentence; the condition
   comes before the command, in active voice; one word per
   concept, no synonym rotation;
   no semicolons, contractions, or parentheses in authored
   prose; one default per decision, alternatives named as
   escape hatches with their scope
   condition; negations are preserved,
   never dropped to compress a sentence. Judge only text the
   diff introduces or changes. Done when each changed passage
   satisfies every clause.
4. **Progressive disclosure and graph linking.** Detail past
   ~5,000 tokens lives in `references/<topic>.md` with an
   explicit load condition; a fact stated in a reference is not
   restated in `SKILL.md`; a process another skill owns is
   referenced by name, never re-taught inline. Done when no
   reference fact is restated in the body.
5. **References.** Title Case H1 plus one intro paragraph (`##`
   sections when the file carries multiple topics); topic-based
   kebab-case filenames, never host or fleet names;
   no dated operational state; one recipe, one owner file —
   the others carry a one-line pointer. Done when every touched
   file satisfies each clause.
6. **Evals and registration.** A new skill carries
   `evals/evals.json` (`skill_name`; each entry `id`, `prompt`,
   `expected_output`, `files`, 3-5 objective assertions) and a
   `.skillignore` containing `evals/`; a touched skill's
   assertions are refreshed in the same change and pass; a new
   or renamed skill appears in all three registration surfaces
   (`README.md` table, `skills.json`, `package.json`). Done when
   the evals parse and pass, and each surface lists the skill.
7. **Markdown gate.** `rumdl` clean on every touched file,
   references included (MD013 wrap at 80 columns, MD032 blank
   line before a list). Done when the check prints no issues.
8. **Moved content.** When a change cuts text from `SKILL.md`
   behind a pointer, read the pointer's target file: every
   distinctive literal of the cut text is present there. The
   body's index or Pitfalls line names the moved fact, so a
   load condition fires for it. A claim that a rule stays in a
   body step is checked against that step as it stands after
   the change. A reference that gains a section lists it in its
   `## Contents`. Grep the literals of every eval assertion in
   the touched `evals.json` and of untouched assertions whose
   supporting lines the diff removed — an author's contrastive
   probe is a claim, not the check. A `description:` edit lands
   in `skills.json`, `package.json` (`agents.skills`) and the
   README row in the same change. Done when every moved fact is
   reachable from a load condition and no assertion lost its
   supporting text.

## Pitfalls

- Pre-existing non-conformance in untouched text is outside the
  flag test; judge only text the diff introduces or changes.
- Restating an owner's rule in this ledger is duplication drift:
  link the owner skill by name instead.

## Verification

Done when each ledger item is recorded pass or fail, every
determinable failure is posted as a finding under the
`sks-review` flag test and blocks `APPROVE` until the author
fixes it or waives it on the PR, and `rumdl` is clean on every
touched file. The reviewer reports, never pushes the fix.

## See also

- `sks-review` — the core pass that invokes this ledger at its
  step 1d.
- `sks-edit` — anatomy and references-coherence owner.
- `sks-edit` `references/text.md` (prose topic) and `sks-edit`
  `references/github-text.md` — instruction-text owners for prose and GitHub
  surfaces.
