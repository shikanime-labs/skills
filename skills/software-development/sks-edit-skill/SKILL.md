---
name: sks-edit-skill
description:
  "Use when creating a brand-new skill or profile for a skills
  catalog: grounded body, evals, manifests, and ship through the dev workflow."
version: 0.6.1
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - skill-authoring
      - catalog
      - evals
    related_skills:
      - sks-curate
      - sks-selfupdate
      - sks-dev
      - sks-adversarial
      - sks-commit
      - sks-pr
      - sks-context
platforms:
  - linux
  - macos
  - windows
---

# Skill Authoring

Create a NEW skill for the catalog: distill a real execution into a grounded
`SKILL.md`, give it honest evals, register it, and ship it through the dev
loop. This is the authoring counterpart to `sks-curate` (which reworks an
existing skill). New profile distributions under `profiles/<name>/` are
authored the same way; registration goes in the README's Agent profiles
section.

Read `references/shikanime.md` when authoring for the shikanime
skills catalog; which skill families ship lives there.

## When to Use

- "Create / add / write a new skill for this catalog."
- "Turn the procedure we just ran into a reusable catalog skill."
- A gap review shows a recurring task with no catalog entry and no user-local
  skill worth promoting.
- Deciding whether source material is a new skill or an amendment to an
  existing one.

Don't use for: improving an existing skill (`sks-curate`), the whole-catalog
pass (`sks-selfupdate`), or skills outside the catalog families (those stay
user-local in the harness skill mirror and never ship in this repo).

## Before You Write

Climb in order; stop at the first rung that holds:

1. **Does it exist?** Search the catalog, the local skill mirror, agent
   memory, and session history for an overlapping trigger or prior art.
   A near-duplicate means extend the existing skill, not create a narrow
   sibling; memory also holds the grounded executions step 3 distills into
   the body.
   - **Rule or skill?** When the source material is a rule or a lens — a
     principle distilled from an essay, a recurring review finding, a
     policy — default to extending the governing skill of the task class it
     constrains (the review pass, the authoring gate, the commit
     conventions) as a numbered step or a topical reference there. Do not
     create a standalone skill for it. A rule hidden in its own skill loses
     to the governing skill that already loads on every instance of the
     task; the standalone variant depends on an agent remembering to load
     it. A standalone skill is right only for material with its own distinct
     trigger AND procedure that no existing skill governs. Name the change
     after the enforcing skill ("the decoherence check in `sks-review` step
     2b"), never after the source essay. If you are about to author a skill
     whose body is one gate applied inside another skill's flow, patch that
     other skill instead.
   - **Does the rule change behavior?** Before patching a rule into a
     governing skill, diff it against what that skill already enforces. If
     the existing steps already produce the same behavior, the prose is
     decoration — drop the distillation entirely, both as a standalone
     skill and as a step patch. Distill source material ONLY where it
     forces a decision the substrate would otherwise get wrong, and name
     that decision in the change description; if you cannot name one,
     discard the idea. A restatement in fancier words is slop.
2. **Does it belong here?** The catalog ships only its own families — see
   `sks-edit-text` references/shikanime.md for the family list.
   Anything else
   is user-local, full stop.
3. **Is it grounded?** The body must be distilled from a real execution you
   ran: the steps that worked, corrections made, exact commands, the
   input/output shapes you hit. If you have not run the procedure, run it
   first — in the `sks-adversarial` sandbox when it is destructive — then
   write from the transcript, never from imagination.

## Anatomy of a Catalog Skill

The audit gate in `sks-selfupdate` enforces every item below; a skill missing one
fails before review.

- `skills/<category>/<name>/SKILL.md` under the Hermes category that
  matches the subject; frontmatter `name` equals the directory.
- Frontmatter fields (all required): `name`, `description`, `version`
  (`0.1.0` for new skills), `author`, `license: Apache-2.0`, `platforms`,
  `metadata.hermes.tags`, `metadata.hermes.related_skills`.
- `description`: imperative `Use when …`, at most 200 characters, names the
  real triggers. Quote it when it contains a colon.
- `related_skills`: every entry resolves to a skill that exists in this repo.
- `evals/evals.json`: `{"evals": [...], "skill_name": "<name>"}`; each entry
  carries `id`, `prompt`, `expected_output`, `files`, and 3-5 objective
  `assertions` gradeable without a human.
- `.skillignore` containing `evals/` (the scanner skips fixtures).

## References Coherence

Every `references/*.md` in the catalog obeys:

- **Header.** A `# Title Case` H1 — the step 3 rule — plus one intro
  paragraph; give it `##` sections whenever the file carries multiple
  topics. A short single-topic fact sheet may stay flat.
- **Filename.** Topic-based kebab-case (`cron-sweep.md`), never host or
  fleet names (`automata-cron.md`).
- **No dated operational state.** Per-run queues, sweep logs, and dated
  resolution lists live in operational state dirs, never in committed
  skills. Evidence dates ("observed 2026-11-16") are fine.
- **One recipe, one owner.** One file owns a procedure; a skill that
  needs it carries a one-line pointer naming the owner — the graph
  linking rule below, applied at file granularity.
- **Repo-local skills.** `.agents/skills/<name>/SKILL.md` in an app repo
  follows these same conventions as catalog skills.
- **Python only.** Every script a skill ships — `scripts/` and eval
  runners alike — is Python, stdlib-only, executable. No shell scripts
  anywhere in the catalog.

## Procedure

1. **Run the procedure for real.** Capture commands as executed and every
   correction ("this flag was wrong", "wait for X before Y"). Those
   corrections become the `## Pitfalls` section.
2. **Isolate.** Open a fresh workspace per `sks-delegate`, pinned to
   `main@origin`; never author in a dirty checkout.
3. **Write `SKILL.md`.**
   - Section order: `## When to Use`, `## Procedure` (numbered, each step
     with a checkable completion criterion), `## Pitfalls`,
     `## Verification`, `## See also`. The heading is always `## Pitfalls`;
     `## Gotchas` is never used.
   - One default tool per decision; alternatives are an escape hatch, not a
     menu.
   - Headings state scope conditions, never paraphrase the title or a
     sibling heading; a restated title adds noise and MD024 duplicates.
   - The body H1 is a Title Case noun phrase of at most three words, with no
     punctuation, no em dash and no repeat of the slug: `# Issue Creation`,
     `# jj Restack`, `# Fused Authoring`. Qualifiers the body already carries
     stay out of the H1.
   - Reference files follow the same H1 rule: a Title Case phrase naming the
     content, never `slug — description`; a per-surface target file is named
     for its surface (`# Alertmanager Alerts`), not for the skill that owns
     it.
   - Paraphrasing parentheticals (excessive parentheses) are prohibited
     unless they justify or qualify the statement — scope conditions,
     command rules, short IDs. A parenthesis that merely restates nearby
     text is deleted.
   - Commands exactly as run, in fenced blocks.
   - Progressive discovery: SKILL.md is the routing skeleton — triggers,
     procedure steps, gate names. Background, tables, and worked detail
     live in `references/<topic>.md` with an explicit load condition
     ("read `references/x.md` when Y happens"); move detail there past
     ~5,000 tokens. A fact stated in a reference is never restated in
     SKILL.md — the body links, the reference states.
   - Graph linking: a process another skill owns is referenced by name
     (`sks-land` owns the merge gates), never re-taught inline — the
     mention IS the link. A convention two skills need lives in its
     owning skill's references; the other links across. Duplication
     between skills is a routing defect: fix by linking, not copying.
4. **Write `evals/evals.json`.** Three prompts: two varied phrasings of the
   trigger, one edge case (adjacent task that should route elsewhere).
   Assertions check the body, not trivia: scope routing, pinned flags, gate
   steps. Never assert the absence of a string that legitimately appears.
   Passing assertions is necessary, not sufficient: run the same prompt in
   isolated contexts, without the skill (or on the previous version's
   snapshot) and with the candidate, then compare. An iteration succeeds
   only when the candidate demonstrates its assertions AND the comparison
   shows no significant regression; a re-read alone never substitutes for
   the comparison.
5. **Register the skill** in all three places:
   - `README.md` catalog table — one row.
   - `skills.json` — `{"name", "description", "path"}` entry.
   - `package.json` — `agents.skills` entry with the same three fields.
6. **Validate locally** (see Verification), then commit per `sks-commit` and
   open the PR per `sks-pr`.

## Pitfalls

- **Non-imperative description never fires.** The description is a trigger;
  "Authoring tools for skills" is decorative. "Use when creating …" routes.
- **Description drift kills triggering.** After writing the body, re-read the
  description: if the body covers triggers the description omits, widen it
  (still ≤200 chars).
- **Evals rot before they run.** Assertions must survive the final body edit;
  re-run them after the last change, in the same commit.
- **MD013 / MD032 are the common CI failures.** Wrap at 80 columns; a list
  needs a blank line before it — including inside `references/` files.
- **Unregistered skill = invisible skill.** A missing `skills.json` or
  `package.json` entry ships a skill the installer never installs; grep all
  three manifests for the name before pushing.
- **`name` must equal the directory**, or skill-manager tooling cannot
  resolve it.

## Verification

```bash
nix develop -c nix fmt              # treefmt incl. rumdl-check (MD013)
uvx rumdl check skills/<category>/<name>/   # edit/ or workflow/
python3 -c "import json; json.load(open('skills.json')); \
json.load(open('package.json')); print('manifests ok')"
# evals assertions pass, run programmatically (case-insensitive for prose)
grep -c '"<name>"' skills.json package.json   # both >= 1
```

Done when: frontmatter parses and matches the anatomy table, evals pass, the
skill appears in all three registration surfaces, and fmt/rumdl are clean.

## See also

- `sks-curate` — rework pass for an existing skill.
- `sks-selfupdate` — whole-catalog loop this skill plugs into.
- `sks-dev` — the shipping loop; authoring is its Phase 3 content.
- `sks-adversarial` — sandbox to ground the procedure in before writing.
- `sks-gist` — the snippet-level sibling: gist a verified one-off, promote to
  a catalog skill when reuse recurs.
