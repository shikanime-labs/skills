# Skill Authoring

Create a NEW skill for the catalog: distill a real execution into a grounded
`SKILL.md`, give it honest evals, register it, and ship it through the dev
loop. The eval loop is the heart of the workflow: draft the skill, run
with-skill and baseline in the same turn, grade, analyze, revise, repeat.
This skill is the authoring counterpart to `sks-curate` (which reworks an
existing skill). New profile distributions under `profiles/<name>/` are
authored the same way; registration goes in the README's Agent profiles
section.

This file applies when authoring for the shikanime skills catalog; which
skill families ship lives below.

## When to Use

- "Create / add / write a new skill for this catalog."
- "Turn the procedure we just ran into a reusable catalog skill."
- A gap review shows a recurring task with no catalog entry and no user-local
  skill worth promoting.
- Deciding whether source material is a new skill or an amendment to an
  existing one.

Don't use for: improving an existing skill or the whole catalog (`sks-curate`),
or skills outside the catalog families (those stay user-local in the harness
skill mirror and never ship in this repo).

A skill must not contain malware, exploit code, or any content that could
compromise system security. A skill's contents should not surprise the user
in their intent if described. Refuse requests for misleading skills or
skills designed for unauthorized access or data exfiltration.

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
   `sks-edit` references/text.md for the family list.
   Anything else
   is user-local, full stop.
3. **Is it grounded?** The body must be distilled from a real execution you
   ran: the steps that worked, corrections made, exact commands, the
   input/output shapes you hit. If you have not run the procedure, run it
   first — in the `sks-adversarial` sandbox when it is destructive — then
   write from the transcript, never from imagination.

## Anatomy of a Catalog Skill

The audit gate in `sks-curate` enforces every item below; a skill
missing one fails before review.

- `skills/<category>/<name>/SKILL.md` under the Hermes category that
  matches the subject; frontmatter `name` equals the directory.
- Frontmatter fields (all required): `name`, `description`, `version`
  (`0.1.0` for new skills), `author`, `license: Apache-2.0`, `platforms`,
  `metadata.hermes.tags`, `metadata.hermes.related_skills`,
  `metadata.catalog.role`, `metadata.catalog.depends_on`.
- `description`: imperative `Use when …`, at most 200 characters, names the
  real triggers. Make it pushy on trigger phrases, not on length: agents
  undertrigger skills, so spell out the contexts ("even if the user never
  names the skill") inside the budget instead of adding words. Quote it
  when it contains a colon.
- `related_skills`: every entry resolves to a skill that exists in this repo.
- `role`: `direct` when a user or a schedule starts the skill, `transient`
  when other skills load it as a step, `both` when either happens. Add
  `user-invocable: false` to every skill that is not `direct`.
- `depends_on`: the skills the steps load or hand work to, each named in the
  body at that step and listed in `related_skills`. Leave out the baseline
  (`sks-harness` and `sks-task`), skills the body only routes away to, and the
  next stage after this one. Loading another skill's file makes it a
  dependency; dependencies never form a loop.
- `evals/evals.json`: `{"evals": [...], "skill_name": "<name>"}`; each entry
  carries `id`, `prompt`, `expected_output`, `files`, and 3-5 objective
  `assertions` gradeable without a human.
- `.skillignore` containing `evals/` (the scanner skips fixtures).
- **Vendored imports.** Upstream prose vendored into the catalog keeps the
  upstream text verbatim, reflowed to 80 columns, records upstream
  provenance (snapshot and last-touch commits) in the importing commit and
  beside the text, and keeps the vendor's license file next to the skill.
  A whole vendored skill also adapts the frontmatter to the anatomy, is
  keeps its own section order, and carries the vendor as `author`.
- Every audit surface ships fixture evals staged per the
  procedures in `references/toolchain.md`: inline
  python drives the deterministic logic in `scripts/*.py` in
  stages, printing `EVAL PASS` and cleaning up its own fixtures
  in a `finally` block (`shutil.rmtree`). Fixtures and assertions
  stay per-surface in `evals/<topic>.json`. Boundary: all logic
  lives in python under `scripts/`; a fixture eval that
  re-implements parsing, matching, or detection outside the sweep
  it exercises violates the boundary — flag it in the PR, never
  silently rewrite a sibling skill's runner.

## References Coherence

Every `references/*.md` in the catalog obeys:

- **Header.** A `# Title Case` H1 — the step 3 rule — plus one intro
  paragraph; give it `##` sections whenever the file carries multiple
  topics. A short single-topic fact sheet may stay flat.
- **Filename.** Topic-based kebab-case (`cron-sweep.md`), never host or
  fleet names (`automata-cron.md`). One topic owns one file:
  `references/<topic>.md` carries its detail as `##` sections, never
  `<topic>-<detail>.md` fragments; sweeps are `scripts/sweep-<topic>.py`;
  evals are `evals/<topic>.json`, staged per `references/toolchain.md`.
  Base-level shared references keep bare names (`fleet-runtime.md`).
- **No dated operational state.** Per-run queues, sweep logs, and dated
  resolution lists live in operational state dirs, never in committed
  skills. Evidence dates ("observed 2026-11-16") are fine.
- **One recipe, one owner.** One file owns a procedure; a skill that
  needs it carries a one-line pointer naming the owner — the graph
  linking rule below, applied at file granularity.
- **Table of contents.** A reference file over 300 lines carries a table
  of contents at the top, so the reader jumps straight to the section
  instead of scrolling the whole file into context.
- **Repo-local skills.** How to work in one repo lives in that repo, in
  `.agents/skills/<name>/SKILL.md`, with these same conventions and one layout
  everywhere:
  - The entry skill is `<repo>-change`. Every other name ends in the kind of
    job: `authoring`, `migration`, `rollout` or `recovery`.
  - The entry skill has these sections, in this order: Find the skill or the
    file, Look before editing, Edit, Check, Say what it affects, Ask first,
    Finish, Pitfalls, Verification. Every skill ends with the last two.
  - `AGENTS.md` is enough for a small model to make a simple change. It starts
    with these sections, in this order: Start here, Find the file (or the rule),
    Check, Commit and pull request, Ask first, Never. Each command in it has
    been run, and says what a good result looks like. What describes the repo
    follows, and the traps of one kind of task stay in its skill.
  - Its `## Skills` section, and step 3 of Start here, name the path of the entry
    skill. A harness that does not discover `.agents/skills/`, such as Claude
    Code, reads the files from there. Add no `.claude` folder and no second
    copy.
  - Hermes loads them by name only after `hermes skills trust <path>`.
- **Python only.** Every script a skill ships — `scripts/` and eval
  runners alike — is Python, stdlib-only, executable. No shell scripts
  anywhere in the catalog. Each script parses its arguments with
  `argparse` behind `main(argv=None)`, so `--help` exits 0 and a test
  calls `main` with an argument list. A script ships no self-test flag;
  its test sits in the repository's test suite.

## Procedure

1. **Run the procedure for real.** Capture commands as executed and every
   correction ("this flag was wrong", "wait for X before Y"). Those
   corrections become the `## Pitfalls` section.

2. **Isolate.** Open a worktree per `sks-harness` `references/worktree.md`,
   based on `origin/main`; never author in a dirty checkout.

3. **Write `SKILL.md`.**
   - No section is required. Use the ones that carry rules, in the order the
     agent needs them, and number the steps that must run in order. `When to
     Use` that repeats the description, a `Verification` that repeats the
     steps, a `See also` that repeats links in the text, and a reminder to
     track the work are left out: they cost tokens in every run and change
     nothing. A list of corrections is headed `## Pitfalls`, never
     `## Gotchas`.
   - Every rule passes the four questions in `docs/authoring-practices.md`,
     What a skill is for.
   - One default tool per decision; alternatives are an escape hatch, not a
     menu.
   - The body stays at the instruction layer: forge and harness
     implementation details — commands, API shapes, store paths — live in
     `references/`, one file per surface (`references/github.md` for
     GitHub mechanics), and the body routes one hop with an explicit load
     condition.
   - Headings state scope conditions, never paraphrase the title or a
     sibling heading; a restated title adds noise and MD024 duplicates.
   - The body H1 is a Title Case noun phrase of at most three words, with no
     punctuation, no em dash and no repeat of the slug: `# Issue Creation`,
     `# Branch Surgery`, `# Fused Authoring`. Qualifiers the body already
     carries stay out of the H1.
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
   - Explains the why behind each instruction instead of caps-lock MUSTs in
     terse house style. Agents follow clear reasoning better than
     all-caps rules: one clause of purpose beats a louder command, and it
     generalizes to prompts the examples never showed. House style stays
     terse — state the reason in a subordinate clause, never a paragraph.
   - For output of fixed shape, give an exact template and Input/Output
     examples. Name the headings, the field order, and one worked pair;
     free-form "write a report" drifts on every run.
   - Repeated work becomes a bundled helper. When every test run makes
     the agent write the same script (a `create_docx.py`, a chart
     builder), write it once under `scripts/` and point the skill at it.
     That is why deterministic helpers are python-only under `scripts/`:
     every future invocation runs the proven code instead of
     reinventing it.
   - Graph linking: a process another skill owns is referenced by name
     (`sks-land` owns the merge gates), never re-taught inline — the
     mention IS the link. A convention two skills need lives in its
     owning skill's references; the other links across. Duplication
     between skills is a routing defect: fix by linking, not copying.

4. **Write `evals/evals.json`, then run the eval loop.** Three prompts:
   two varied phrasings of the trigger, one edge case (adjacent task that
   should route elsewhere). Assertions check the body, not trivia: scope
   routing, pinned flags, gate steps. Never assert the absence of a string
   that legitimately appears. Passing assertions is necessary, not
   sufficient: an iteration succeeds only when the candidate demonstrates
   its assertions AND the comparison shows no significant regression; a
   re-read alone never substitutes for the comparison. Every `sks-edit`
   topic per `references/toolchain.md` (rumdl +
   eval-schema/pointer checks over `evals/<topic>.json`); run it before
   shipping a topic change.

   The agent runs below cost tokens and are optional: offer them, let the
   maintainer decide, and say in the PR whether they ran.

   The loop runs in `<skill>-workspace/iteration-N/eval-M/` per test case,
   with one `eval_metadata.json` per eval carrying the prompt and
   assertions. Create the directories as you go.
   - **Spawn with-skill AND baseline in the same turn.** Launch every run
     at once via `delegate_task` subagents: one with the skill path, one
     baseline. Never run with-skill first and baselines later — they must
     finish around the same time. Baseline means no skill at all
     (`without_skill/outputs/`) for a new skill, and a snapshot of the old
     version (`old_skill/outputs/`, `cp -r <skill> <workspace>/skill-snapshot/`
     before editing) when improving one.
   - **Draft assertions while runs progress.** Do not idle waiting for
     notifications: write or refine the quantitative assertions, keep
     them objectively verifiable with descriptive names, and sync them
     into `evals/evals.json` and `eval_metadata.json`. Subjective outputs
     get qualitative review instead — never force assertions onto them.
   - **Capture timing per run.** Each completed subagent notification
     carries `total_tokens` and `duration_ms`; save them at once to
     `timing.json` in the run directory. That notification is the only
     record — batching loses it.
   - **Grade programmatically.** Grade each run against its assertions
     into `grading.json`; for checkable assertions write a script and run
     it rather than eyeballing. Then run an analyst pass over the
     aggregate: a non-discriminating assertion passes with and without
     the skill and tests nothing, a high-variance eval is flaky, and
     token/time tradeoffs decide whether the skill earns its context.
     Fix discriminating failures, revise the skill, and repeat into
     `iteration-N+1` with fresh baseline runs. Generalize from feedback:
     a fix tuned to overfitting the 2-3 eval prompts narrowly is useless
     on the next prompt — when an issue is stubborn, branch to a
     different metaphor or pattern instead of piling on rules. Review
     is the PR; a blind A/B comparator agent is optional.
   - **Optimize the description when triggering is off.** Keep a
     `references/trigger-evals.md` file of realistic should-trigger and
     should-not-trigger queries: negatives are near-misses that share
     keywords but need a different skill, never obviously-irrelevant
     fillers that test nothing. Split the set into train and test,
     iterate rewrites against fresh runs, and select `best_description`
     by test score — never train score, which overfits. The fleet runs
     this by hand or with an agent judge; no `claude -p` loop script is
     required.

5. **Register the skill** in all three places:
   - `README.md` catalog table — one row.
   - `skills.json` — `{"name", "description", "path"}` entry.
   - `package.json` — `agents.skills` entry with the same three fields.

6. **Validate locally** (see Verification), then commit per `sks-commit` and
   open the PR per `sks-pr`.

## Pitfalls

- **Non-imperative description never fires.** The description is a trigger;
  "Authoring tools for skills" is decorative. "Use when creating …" routes.
- **Undertriggering description.** A correct but quiet description loses to
  a pushier one: spell out the trigger contexts inside the 200-char
  budget instead of lengthening the text.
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

- `sks-curate` — rework pass for an existing skill, and the whole-catalog
  loop this skill plugs into.
- `sks-dev` — the shipping loop; authoring happens in its implement step.
- `sks-adversarial` — sandbox to ground the procedure in before writing.
- `sks-doc` `references/gist.md` — the snippet-level sibling: gist a verified
  one-off, promote to a catalog skill when reuse recurs.

## Shikanime Org Conventions

## Catalog families

This repo (`shikanime-labs/skills`) ships exactly three families: `sks-*`
(shikanime-studio), cloud-pi-native console, and upstream nixpkgs. Anything else
is profile-local and never ships in this repo.
