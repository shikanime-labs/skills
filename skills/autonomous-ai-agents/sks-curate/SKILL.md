---
name: sks-curate
description: >-
  Use when improving, compressing or resyncing skills and profiles, evolving the
  agent from experience, or turning a source (URL, book, code directory, notes)
  into a skill: evals, one PR, resync.
version: 0.9.0
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: direct
    depends_on:
      - sks-delegate
      - sks-dev
      - sks-edit
      - sks-issue
      - sks-land
      - sks-pr
      - sks-project
      - sks-review
      - sks-swarm
      - sks-task
  hermes:
    tags:
      - skill-maintenance
      - compression
      - token-efficiency
      - distillation
      - resync
      - self-evolution
      - experience-mining
    related_skills:
      - sks-dev
      - sks-edit
      - sks-harness
      - sks-project
      - sks-review
      - sks-commit
      - sks-delegate
      - sks-land
      - sks-pr
      - sks-swarm
      - sks-issue
      - sks-task
      - sks-adversarial
platforms:
  - linux
  - macos
  - windows
---

# Skill Curation

Refine an existing skill or profile in the catalog: improve its guidance,
compress it to a lean token budget, and keep its evals honest. Profiles evolve
alongside skills: for `profiles/<name>/` the target is `distribution.yaml` and
`SOUL.md` instead of `SKILL.md`; profiles ship no cron jobs, and cron curation
routes to `sks-schedule` (Hermes cron ownership). Curation is a rework pass,
not a rewrite from scratch — the skill already encodes proven procedure; your
job is to make that procedure sharper and cheaper to load.

## When to Use

- "Learn this", or turn a URL, a code directory, a book, a spec or notes
  into a skill: read `references/learn.md` and follow it instead of the
  procedure below.
- "Update / improve / resync the catalog", "all skills", or a fresh host
  whose agent has no profiles yet: read `references/whole-catalog.md` and run
  that pass. It audits and curates every skill, ships one PR (`sks-dev`,
  isolated by `sks-delegate`, landed by `sks-land`), then resyncs the local
  agents and, through `sks-swarm`, every A2A peer.
- "Update every instance / every agent in the cluster" with nothing to ship:
  run step 5 of that pass alone, against the landed `main`.
- "Evolve yourself", "improve the catalog from what you learned", or friction
  that keeps coming back with no named target: read `references/evolution.md`
  and run one cycle, tracked in an issue (`sks-issue`). It also covers memory,
  conventions, cron and config, and never merges its own PR.
- "Improve / tighten / compress <skill>."
- "Make <skill> more token-efficient."
- "Update <skill> after the workflow it describes changed."
- "Curate the catalog before shipping the next batch of skills."
- A review found the skill wordy, redundant, or drifting from the procedure.

Don't use for authoring a brand-new skill from your own work (`sks-edit`
`references/skill.md`); curation starts from an existing `SKILL.md`.

## How a skill earns its keep

A skill loads into a context budget; every token it costs should earn its
place. Four properties decide whether a body is worth its weight:

1. Grounding — the steps are distilled from a real execution (a task you
   actually ran, corrections you made, the input/output formats you hit), not
   generic advice. If a section could apply to any repo, it is not grounded.
2. Gap-filling — it adds exactly what the agent lacks: project
   conventions, non-obvious edge cases, exact commands. It omits what the
   agent already knows (how git works, what a PR is).
3. Decisiveness — one default tool/approach per decision. Alternatives are
   an escape hatch, not a menu.
4. Self-sufficiency — templates for fixed output formats, checklists for
   multi-step flows, validation loops (do, check, fix, repeat) for fragile
   or destructive operations.

## Curation procedure

1. Scope. Confirm the target skill exists and read its current `SKILL.md`,
   `evals/evals.json`, `.skillignore`, and any `references/`. Record a
   baseline: `wc -l SKILL.md`, a token estimate, and the evals assertion
   list. You cannot judge compression without a number to beat.
   - Whole-catalog shortcut: `scripts/catalog-audit.py <repo-root>` prints the
     per-skill JSON audit: frontmatter fields, name and directory match,
     Use-when trigger, tracker line, dangling references, eval-manifest parse,
     description drift against the published manifests, lists a formatter
     flattened into prose, references that tell the reader to load the file
     they are already in, and roles that contradict the dependency graph.
     Cross-skill pointers and skill names the catalog does not hold surface as
     notes; quoted progressive-disclosure examples can still flag as missing.
     Classify against sibling skill directories before acting on a flag.
   - Tracker line: the body must name the execution ledger and what one entry
     is ("Track one entry per <unit> in the execution ledger (`sks-task`)").
     The common rule for completing and skipping an entry lives in
     `sks-harness`; a copy of it is entropy. A procedural skill without the
     line fails the audit.

2. Decide the operation. From the baseline and the trigger, pick one:
   - Improve — the procedure is right but guidance is thin: add pitfalls,
     exact commands, a template, a checklist. Expect the body to grow, then
     re-compress the rest to hold the budget.
   - Compress — the body is over budget, wordy, or padded with what the
     agent already knows: cut prose, merge duplicate phases, prefer tables
     and lists over sentences, delete content that repeats `related_skills`.
   - Update — the workflow it describes changed: revise commands, gates, and
     pitfalls; reconcile the `## When to Use` triggers.

   Curation measures the catalog, not vibes: a skill whose body duplicates a
   sibling's rule is folded into its owner (translation surface shrink). The
   audit reports the count of dominant paradigms per family as a number, and
   the pass targets bringing that number down or holding it flat — never up
   without justification.

   Reconcile `role` and `depends_on` with the reworked body: a step that now
   loads another skill adds a dependency, and a removed step drops one. When
   either changes, regenerate the table in `docs/agent-workflow.md` with
   `scripts/catalog-audit.py --roles <repo-root>` and the README role column.

   A catalog-wide stocktake adds two operations to the per-skill ones: Retire
   (low quality, stale, or cost-asymmetric) and Merge (substantial overlap with
   another skill — name the target and what to integrate). Every verdict carries
   a self-contained reason citing its evidence: "Superseded" or "Too long"
   states nothing a reviewer can act on. Scope the pass by what changed — when
   prior results exist, re-evaluate only the skills whose files changed since;
   otherwise take the full inventory. Missing usage data is unmeasured, never
   evidence for retiring a skill.

3. Apply the distillation pass. Classify each edit by axis: invariant
   edits fix cross-domain agentic deficiencies (planning, tool use, context
   management, delegation); domain edits carry the knowledge, procedures,
   and constraints of the skill's own domain. Rework the body against the four
   properties above and the compression checklist below. Use
   progressive disclosure: keep `SKILL.md` under ~500 lines / ~5,000
   tokens and push
   reference detail into `references/` with an explicit load condition ("read
   `references/<topic>.md` when the API returns a non-200"), never a generic
   "see references/". A block moved between files takes its pointers with it:
   a reference folded into another file must not keep telling the reader to
   load that same file.

4. Refresh `evals/evals.json`. Write the new assertions FIRST, derived
   from the old body plus the intended delta — never after reading the
   reworked body (self-authored exams grade themselves as passing); then
   make them self-consistent with the final body. Re-run the assertions
   programmatically
   (case-insensitive for prose checks); assert scope behavior, not the absence
   of a string that legitimately appears (a skill's own name, its
   `related_skills`). Update `expected_output` for any prompt whose behavior
   you changed.
   Contrastive probe: run the UNCHANGED assertion set over the old body (`git
   show <old-ref>:skills/<category>/<skill>/SKILL.md`) and the new body, then
   diff the pass/fail flips per the contrastive grading procedure in
   `sks-edit` `references/toolchain.md` (inline grade snippet there; exit 1 on
   any regression). A true-to-false flip is a regression — fix the body before
   shipping; false-to-true flips are the measured gain. On a rename, the only
   acceptable regressions are assertions that name the old slug; any other flip
   is a lost rule.
   **The probe grades by literal containment:** every word of ≥4 letters minus
   stopwords, or every `'quoted'` literal, must appear in the body lowercased.
   Derive each new assertion FROM the body's own sentence — copy its words — and
   pre-check with the grade snippet in `sks-edit` `references/toolchain.md`
   before writing it; a hand-worded assertion fails on a synonym (`verdict` vs
   `verdicts`, `sends` vs `go`) and costs a round trip each. Run the pre-check
   in a script that exits before the write when any assertion misses, never
   apply-and-hope. Three containment traps the pre-check must cover: a
   `'quoted'` literal must sit on ONE line of the wrapped body — a phrase
   spanning the 80-column wrap fails even though the sentence is present, so
   check candidate literals against the actual file lines, not the logical
   sentence; the assertion frame itself ("Body directs / documents / pairs …")
   contributes verbs the body never uses — run the frame's own words through the
   snippet and rewrite each miss with body-native wording ("Body: read …"); and
   a rule that lives in a `references/<file>.md` body grades against THAT file,
   not `SKILL.md` — probe old and new on the touched surface and confirm the
   assertion is false on the old surface (discriminative), not merely true on
   the new.
   A discriminative assertion proves the text is new, not true: a command
   the curator distilled is a probeable claim — check each one against the
   binary (`<cmd> --help`, a dry-run) before it ships.

5. Validate. JSON-parse both manifests touched, run the evals assertions,
   and wrap markdown at 80 columns (MD013). Prefer `nix develop -c nix fmt`
   (full formatter set); a bare `nix fmt` outside the devenv skips
   rumdl-check. **Also run `rumdl` directly** over every file you touched,
   including each `references/` file you created or extracted
   (`uvx rumdl check <dir>`). CI runs `rumdl-check` across the whole tree; a
   locally-absent `rumdl` binary makes `treefmt` skip it silently and the
   failure only surfaces after push. Confirm the frontmatter `name` still
   matches the directory and the description is still an imperative
   `Use when …` under 200 characters. Attribute a formatter's "N changed"
   count against `git status` — treefmt re-touches an already-formatted
   tree, so the committed diff, not that counter, is the proof.

6. Report the delta. State lines and tokens before/after, what you cut or
   added, and whether the evals changed. "Compressed" is a claim — prove it
   with the numbers.

Track the pass in the execution ledger: one entry per step of the curation
procedure, marked complete only when the step's done condition holds and its
output is verified, and marked skipped when the step does not apply
(`sks-task`).

## Compression checklist

Delete or rewrite anything that matches:

- Restating the obvious — how git/PRs/`gh` work, generic repo hygiene.
- **Repeating a sibling skill** — content already owned by a
  `related_skills` entry (say "see `sks-commit`", don't re-teach it).
- **Two ways to do one thing** — keep the default, drop the alternatives
  (unless a fallback is genuinely load-bearing).
- **Prose that a table or list carries** — one row beats three sentences.
- **Orphan references** — `references/` files nothing loads; either add the
  explicit load condition or delete them.
- **Stale versions/gates** — commands or rules the workflow no longer uses.
- **Invented abbreviations** — `cfg`/`impl`/`req`/`fn` split the same as the
  full word at the tokenizer, save zero tokens, and force a decode. Keep
  standard acronyms (DB/API/HTTP); keep the full word otherwise.
- **Causal arrows** — a `→` is its own token and saves nothing; write the
  plain words.
- **Paraphrasing parentheticals** — a parenthesis that merely restates
  nearby text; keep it only when it justifies or qualifies the statement.
- **Long compound sentences** — one idea per sentence, target ≤ 20 words,
  active voice. Same term for the same thing, no synonym rotation.
- **Negation flips** — never drop `not`/`never`/`no`/`only`/`except` to save a
  token; flipping a guard is worse than any saving.

Compression is bounded by clarity: a one-line answer the reader cannot act on
is not cheaper, it is broken. When a choice cuts a real corner, leave a note
naming the ceiling and the upgrade path.

## Pitfalls

- **Description drift.** After a big rework the description may no longer
  match the body; keep it a 200-char imperative that names the real triggers,
  or the skill stops firing when it should.
- **Evals rot with the body.** The most common curation failure is editing the
  body and leaving assertions that now fail or assert stale behavior. Refresh
  them in the same pass, in the same commit.
- **Eval JSON round-trips widen the diff.** Loading and dumping
  `evals/evals.json` unescapes `\u003c` and rewrites assertions you never
  touched. Insert new assertions by raw string replacement after an anchor
  line, then JSON-parse the result to verify. Start a multi-edit shell script
  with `set -e` and anchor each insert on one physical line the formatter
  cannot rewrap, asserting exactly one match. The script
  must also be idempotent (skip an edit whose `old` is gone and `new` present)
  and ordered: an earlier rename rewrites the very lines a later anchor
  quotes verbatim, so anchors either target post-rename text or the script
  stops mid-run with half the edits applied.
- **Running python in the catalog writes `__pycache__` into the tree.** Run
  snippets with `PYTHONDONTWRITEBYTECODE=1`; the `.gitignore` keeps the
  `.pyc` out of status but not off disk.
- **Budget is per-load, not per-edit.** A skill can grow when improving; the
  budget is the final body. Improve-then-compress so the result lands lean.
- **Don't break the trigger by over-tightening.** Cutting the description to
  save tokens can strip the `Use when` contexts; keep at least the imperative
  and the primary context.
- **Compression ≠ deletion of safety.** Never remove the validation loops,
  input checks, or gate steps that prevent data loss or broken landings —
  those keep the skill safe, not fluffy.
- **Extracted files are linted too.** When you move a block into `references/`,
  CI runs `rumdl-check` (MD032/MD013) over those files as well as `SKILL.md`.
  A `MD032` (list must be preceded by a blank line) in a freshly written
  reference file is the most common miss — `uvx rumdl check` catches it before
  the push, a missing local `rumdl` binary does not.
- **A code span wrapped before `<...>` trips MD033.** When the 80-column wrap
  puts a placeholder such as `<head>` at the start of the next line, the lint
  reads it as inline HTML. Rewrap so the span stays on one line, or move it
  into a fenced block, then run `uvx rumdl check` on the file.
- **Orphan reference = create, don't delete.** If the body points at
  `references/<x>.md` that does not exist, the author intended progressive
  disclosure — create `<x>.md` with the extracted content and keep the
  load-on-demand pointer. Deleting the pointer loses the documented detail;
  creating preserves it.
- **Run the laziness ladder on the body itself.** Before adding guidance,
  check rung 2 (already in a sibling skill / reference?) — extraction beats
  duplication, and the compression checklist above is the ladder applied to
  prose. This skill finds and removes the bloat; the structural audit step
  applies the same lens whole-repo.
- **The local skill mirror drifts ahead of the repo.** The operational clone
  routinely runs hundreds of lines ahead of its repo twin — months of session
  learnings accumulated only in the operational clone. When curating, DIFF BOTH
  CLONES first and consolidate
  the mirror's learnings into the repo (body or `references/`); otherwise the
  next harness sync silently deletes them (the resync itself
  is `references/whole-catalog.md` step 5). Consolidate by CONTENT, not
  by line: parse the mirror-only hunks into rules (bullets, paragraphs,
  frontmatter version), assert each lands (`'phrase' in body` per rule —
  line-level diffs stay nonzero after a reflow), and reconcile the version bump
  (take the mirror's higher version, never downgrade). Classify
  before merging: `diff -rq` per skill dir narrows the dirty set; when
  every repo-side-only line is old wording the mirror already corrected
  (the mirror file is a strict superset), copy the mirror file wholesale
  instead of hand-merging; only both-sides-unique files merge by content.
  Join mirror paths at the mirror root plus the repo-relative
  `skills/<category>/<name>` — never nest the two roots. The repo lint is
  stricter than the mirror's: run the repo gate immediately after any
  copy, because mirror text carries MD013 long lines, MD038 spaces inside
  code spans and MD064 space runs the mirror tolerated; an inline code
  span carrying leading spaces cannot be escaped reliably — move it into
  a fenced code block.
- **Lessons land as catalog edits, never as mirror edits.** A session
  that learns a durable rule records it in a dedicated worktree on
  a branch and ships it as its own small PR through this curation
  flow. The live mirror at `~/.hermes/skills` is a consumer checkout
  that only tracks catalog `main`; in-place edits there leave the
  mirror dirty, are dropped by the next resync, and strand the lesson
  outside review. The mirror check has three steps. First, scope:
  `git status --porcelain` in the mirror must stay empty between resyncs,
  but it needs a Git checkout — the manual install
  route copies directories into `~/.hermes/skills` without one, and
  there the check is skipped rather than run. Second, committed
  lessons: an empty status does not prove clean — a lesson committed
  in place leaves the tree dirty against the catalog tip, so diff the
  mirror tree against `main` too. Third, classify: a non-empty result
  can hold sibling-session work that is not a lesson — port only the
  hunks that read as durable rules, through a worktree and a PR.
- **Bulk-append passes must assert per rule, not per run.** When consolidating
  mirror-only bullets into a section, extract each bullet from the mirror,
  verify it is absent before inserting and present after (`count >= 1` per
  bullet); a block-level insert can silently drop or duplicate siblings on a
  reflowed target. Sweep `` `\n{3,}` `` to a single blank line after block
  inserts — rumdl MD012 fires on the double blank lines they leave.
- **Curate in a worktree, never `cp` over it.** When the user's tree is dirty,
  check the PR commit out in a fresh `git worktree add ../<name> <rev>` and
  edit there. Never copy the user's on-disk (possibly already-edited) file
  over the worktree's pristine PR file — that clobbers the base and produces
  a bogus diff. If you must move state, abandon the worktree's working-copy
  change with `git restore .`, then `git switch --detach <rev>` to re-anchor
  on the pristine base before porting fixes.
- **Host-specific tokens ride along silently.** A skill ships to every
  harness in the catalog. A host variable or host path inside a `bash` fence
  is literal text on a harness that does not define it, and a frontmatter
  key one harness tolerates may be rejected by another. Resolve executable
  fences to portable forms (`$(pwd)`, an explicit path) and keep the
  frontmatter key set valid on every target host before the skill PR — the
  audit checks fields, not fence portability.

## Verification

```bash
wc -l SKILL.md                # budget check
nix develop -c nix fmt        # treefmt incl. rumdl-check (MD013)
uvx rumdl check . # markdown lint over SKILL.md + references/ (MD032/MD013)
                  # — catches what a missing local rumdl binary hides
# evals assertions pass, run programmatically (case-insensitive for prose)
```

Done when the body is within budget, evals pass and match the body, the
description still triggers, and the before/after delta is stated in numbers.
Flip the curating PR's board card to `Done` (`sks-project`).

## Compliance probe

Curation grades the body; only a probe grades behavior — whether agents
actually follow the skill once it is loaded. Evals assert the text is right;
they cannot show the harness obeys it. When a rework changes a procedure the
harness must execute, or evals pass while misbehavior persists, measure
adherence instead of assuming it: read `references/compliance-probe.md` when
probing whether a skill or rule is followed.

## Repo-specific curation notes

- Shikanime-org specifics (mirror-catalog recovery): read
  `references/shikanime.md` when operating in shikanime repos.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first.
- `docs/agent-workflow.md` — load when deciding which skill owns a change or
  when curating a skill that other skills point at.
- `sks-dev`, `sks-commit`, `sks-pr`, `sks-land` — the shipping loop of the
  whole-catalog pass.
- `sks-edit` `references/skill.md` — authoring a new skill (curation starts
  from an existing one).
- `sks-dev` — the loop curation changes ship through.
- `sks-review` — review lens that often flags skills worth curating.

## Cleanup

Resources a curation pass creates, and their removal.

### Worktrees

Curation checks out revisions in fresh worktrees
(`git worktree add ../<name> <rev>`). `git worktree remove` drops the
registration and the directory together. Remove when the pass closes:

```bash
git worktree remove ../<name>
```

### Probe scratch

Contrastive runs use the grade snippet from `sks-edit`
`references/toolchain.md`, saved as a scratch script in the catalog
tree, where it writes `__pycache__` beside itself; old/new bodies
usually mean two more scratch files. Remove the scratch bodies and
any `__pycache__` (`find <dir> -name __pycache__`); the catalog
`.gitignore` keeps new ones out of status but not off disk.
