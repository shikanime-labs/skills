---
name: sks-curate
description: >-
  Use when improving, merging, compressing or resyncing skills and profiles,
  evolving the agent from experience, or turning a source (URL, book, code
  directory, notes) into a skill: evals, PR, resync.
version: 0.11.0
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: direct
    depends_on:
      - sks-dev
      - sks-doc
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
      - sks-land
      - sks-pr
      - sks-swarm
      - sks-issue
      - sks-task
      - sks-adversarial
      - sks-doc
platforms:
  - linux
  - macos
  - windows
---

# Skill Curation

Rework an existing skill or profile: sharpen its guidance, cut it to a lean
token budget, and keep its evals honest. For `profiles/<name>/` the target is
`distribution.yaml` and `SOUL.md`; profiles ship no cron jobs (`sks-schedule`).
Curation is a rework, not a rewrite from scratch.

## When to Use

One skill ("improve, tighten or compress <skill>", "update <skill>, its
workflow changed") follows the procedure below. The rest have their own file,
and track one ledger entry per skill (`sks-task`):

| The request | Read |
| --- | --- |
| Too many skills, too much process, too many tokens, or a skill that may not need to exist; the same treatment for another catalog | `references/lean-pass.md` |
| Update, improve or resync the catalog, "all skills", or a fresh host with no profiles yet | `references/whole-catalog.md` |
| Update every agent in the cluster, with nothing to ship | step 5 of `references/whole-catalog.md`, against the landed `main`; it reaches the peers through `sks-swarm` |
| "Evolve yourself", or friction that keeps coming back with no named target | `references/evolution.md`: one cycle, tracked in an issue (`sks-issue`), never merges its own PR |
| Memory is full, repeats itself or is out of date | `sks-doc` `references/knowledge.md`, Distill memory |
| "Learn this": a URL, a code directory, a book, a spec or notes | `references/learn.md` |

Don't use for authoring a brand-new skill from your own work (`sks-edit`
`references/skill.md`); curation starts from an existing `SKILL.md`.

## Curation procedure

1. **Scope.** Read the skill's `SKILL.md`, `evals/`, `.skillignore` and
   `references/`. Record a baseline: words, lines and the assertion list. When
   the skill is also installed as a copy, read `references/local-copies.md`
   first, because the copy may hold lessons the repository lacks.
   - Whole-catalog shortcut: `scripts/catalog-audit.py <repo-root>` prints the
     per-skill JSON audit. Check a note against the sibling skill directories
     before you act on it.
   - After a harness upgrade, read `docs/harness-gaps.md`: a gap that has closed
     takes its line and the text that filled it with it.

2. **Sort every rule** with the four questions in `docs/authoring-practices.md`,
   What a skill is for. Then pick the operation:
   - Improve: the procedure is right but thin. Add pitfalls, exact commands, a
     template. Then compress the rest to hold the budget.
   - Compress: the body is over budget or repeats what the agent knows.
   - Update: the workflow changed. Revise commands, gates and triggers.
   - Merge or retire: a sibling owns the step, or nothing needs it. Name the
     target and the evidence. "Too long" is not evidence, and missing usage
     data is unmeasured, never a reason to retire a skill.

3. **Rework the body.** Keep `SKILL.md` under ~500 lines / ~5,000 tokens. Use
   progressive disclosure: detail that only some runs need moves to
   `references/` with an explicit load condition, never a generic
   "see references/".
   - A block moved between files takes its pointers with it.
   - Reconcile `role` and `depends_on` with the reworked body. When either
     changes, regenerate the table in `docs/agent-workflow.md` with
     `scripts/catalog-audit.py --roles <repo-root>`, and the README role column.
   - The description lives in four places: the frontmatter, `README.md`,
     `skills.json` and `package.json`. Change all of them together.

4. **Refresh the evals** in the same commit. Write the new assertions FIRST,
   derived from the old body plus the intended change. Read
   `references/evals.md` before touching the file: it holds the contrastive
   probe over the unchanged assertion set and the traps of the literal grader.

5. **Validate**, from the repository root:

   ```bash
   nix fmt --accept-flake-config
   uvx rumdl check .
   audit=skills/autonomous-ai-agents/sks-curate/scripts/catalog-audit.py
   uvx --with pyyaml python "$audit" .
   uvx --with pyyaml pytest -q
   ```

   Run `rumdl` directly as well: a missing binary makes the formatter skip it
   silently, and CI then fails. Judge the change by `git diff`, not by the
   formatter's "N changed" count.

6. **Report the delta** in numbers: lines and words before and after, what you
   cut or added, and which evals changed. Then ship through `sks-dev`: one PR
   (`sks-pr`), landed on the user's word (`sks-land`), and its board card
   flipped to `Done` (`sks-project`).

Evals grade the text, not the behavior. When agents still misbehave with green
evals, or a rework changes a procedure they must execute, read
`references/compliance-probe.md`.

## Compression checklist

Delete or rewrite anything that matches:

- **Known to the model**: how git, pull requests or `gh` work, generic hygiene.
- **Repeated from a sibling skill**: name the owner instead of re-teaching it.
- **Two ways to do one thing**: keep the default, and an alternative only when
  it is a real fallback.
- **Prose that a table or list carries.**
- **Stale** versions, commands or gates.
- **Invented abbreviations and causal arrows**: `cfg` or `→` saves no token and
  forces a decode. Standard acronyms stay.
- **Long compound sentences**: one idea each, about 20 words, active voice, the
  same term for the same thing.

## Pitfalls

- **Compression is not deletion of safety.** Keep the validation loops, input
  checks and gate steps that prevent data loss or a broken landing.
- **Never drop `not`, `never`, `no`, `only` or `except`** to save a token. A
  flipped guard costs more than any saving.
- **Do not over-tighten the description.** Keep `Use when`, at most 200
  characters, and the words a user would say first.
- **A pointer to a missing reference** means the detail was meant to exist.
  Create the file, do not delete the pointer.
- **A code span wrapped before `<...>` trips MD033.** When the wrap puts a
  placeholder at the start of a line, the lint reads it as HTML. Rewrap it.
- **Curate in a worktree, never `cp` over it.** Copying the user's edited file
  over the pristine one clobbers the base and produces a bogus diff.
- **Host-specific tokens ride along silently.** A host variable or path inside a
  `bash` fence is literal text on another harness, and a frontmatter key one
  harness tolerates may be rejected by another. The audit does not check this.

## See also

- `sks-harness`: environment and harness facts, tool choice; read it first.
- `sks-review`: often flags skills worth curating.
- `references/shikanime.md`: recovering a mirror, in shikanime repos.
