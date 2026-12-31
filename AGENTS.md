# Skills

A curated catalog of self-improved agent skills for Hermes, Mistral Vibe,
dsh, and Claude Code agents. Each skill lives in its own
directory with a `SKILL.md`.

**Languages:** Markdown (`SKILL.md`), Python (skill scripts, `tests/`)

## Structure

Categories mirror the Hermes built-in `skills/` folders; every skill
keeps its `sks-*`/`cpn-*` name and org specifics stay in per-skill
`references/`:

- `skills/devops/` — operates a running system: release cut, patch
  backport, milestone train, repo bootstrap, landing, maintenance
- `skills/software-development/` — operates on code: the authoring family
  (`sks-edit`, one topic file per subject in its `references/`), the local
  code loop (dev, review, commit, branch surgery), and the GitHub code-review
  loop (issue, PR, comment, discussion, triage and its notification sweep) —
  Hermes files its own `github` skill here
- `skills/security/` — the audit family: `sks-audit`, one topic file per
  surface in its `references/`
- `skills/productivity/` — operates on information about work: planning,
  board loops, reporting, context, docs, gists
- `skills/autonomous-ai-agents/` — agent orchestration and substrate
  (fan-out, swarm, curation, identity switching, sandbox)
- `tests/` — pytest suite for the skills' `scripts/`; `nix flake check`
  runs it, here and in CI
- `README.md` — Installation and usage documentation

**Instruction versus implementation.** `SKILL.md` is the instruction
layer — triggers, ordered steps, gates, exit conditions, pitfalls —
written host-neutral and org-neutral. `references/` is the implementation
layer, one file per surface: `references/github.md` for GitHub mechanics
(`gh` commands, GraphQL and REST shapes, field names, exit codes,
merge-queue and bot mechanics). The GitHub surface always carries the
`github` prefix — `github.md` when single, `github-<subtopic>.md` when a
skill splits that surface past ~100 lines — never `gh-*`. Then
`references/<host>.md` for another forge or harness and
`references/<org>.md` for organization conventions. A command that would
change if the forge changed is implementation and moves; the skill's own
substrate (`nix`, `uv`) stays. The body routes one hop with an
explicit load condition ("read `references/github.md` when a required
check is red"), never a bare "see references/". Full rule:
`docs/authoring-practices.md`, Single file versus references/.

## Workflow

One doctrine — the lifecycle is **discussion → issue → issue comments → PR**.
The issue body is the problem statement with acceptance criteria as a
command-decidable tasklist; the PR proves it. Skill bodies
are host-neutral and org-neutral (Instruction versus implementation,
under Structure); organization-specific conventions load on demand from
one common file per org in `sks-harness` (`references/shikanime.md`,
`references/cloud-pi-native.md`). A skill ships a file of the same name
only for what is specific to it, and never copies a common rule.

## Version Control

Use git for all local work: clone with `git clone`, develop on a branch
(`git checkout -b <branch> origin/main`), push with `git push -u origin
<branch>`. Release tags are signed annotated tags: `git tag -s` +
`git push origin vX.Y.Z`. Fetch before starting: `git fetch origin` —
stale clones produce empty-diff PRs.

## Commit Style

- Plain-text capitalized title, no conventional-commit prefix.
- Body is labeled, one label per line where applicable:
  - `Design:` — files or skills the change is grounded in.
  - `Related:` — companion files, issues, or PRs.
  - `Issue: #N` — the linked ticket (reference only; the PR↔issue link is
    Development metadata, the Development-link procedure in `sks-triage/references/pr-scope.md`).
  - Free prose explains the atomic change: what and why. Code carries no
    matching comment — zero comments by default, extract structure
    (subfunction, named intermediate) instead; a comment only for facts
    unreachable from the repository (workaround trick, algorithm source,
    external service error quirk, non-obvious invariant), per
    `skills/software-development/sks-edit/references/text.md`, Comment Policy.
- Footers mandated by policy:
  - `Signed-off-by:` — required; commits must be signed (see Protect `main`).
  - `Change-Id:` — keep the originating change's id when amending.
- Nix: dotted assignment (`a.b.c = v;`) for a single leaf under a shared
  parent key; a record literal once two or more keys share the parent, keys
  sorted
- Wrap Markdown lines at 80 columns and run `nix fmt` before shipping.

Example: Wire release management, milestone metadata, trunk-based stacking

```text
Encode four principles into the workflow substrate and skills.

Design: README.md, AGENTS.md
Related: skills/
Signed-off-by: Shikanime Deva <22115108+shikanime@users.noreply.github.com>
```

## Protect `main`

- Require 1 approving review
- Require linear history (no merge commits)
- Require signed commits
- Squash+rebase merge only
- Land through the merge queue: arm auto-merge after approval, the
  `Integration` build runs on the queue batch

## Adding a New Skill

1. Create a directory under the Hermes category matching what the skill
   operates on — categorization table and tie-breakers in
   `docs/authoring-practices.md`
2. Write a `SKILL.md` following the
   [skill authoring](https://hermes-agent.nousresearch.com/docs) format and the
   authoring practices below
3. Add the skill to the catalog table in `README.md` and both manifests
   (`skills.json`, `package.json` `agents.skills`)
4. Commit with a descriptive message

## Skill Authoring Practices

The full practices distillation — grounding in real execution, context
spend, defaults not menus, pitfalls over general advice, description
triggers, evals — lives in docs/authoring-practices.md. Read it before
authoring or materially editing any SKILL.md.

## Skill Categories

The five `skills/` directories are listed under Structure; the
categorization table and tie-breakers live in `docs/authoring-practices.md`.
Bodies stay at the instruction layer; implementation and org specifics
live in per-skill references loaded on demand.

_Each skill must include a valid `SKILL.md` with YAML frontmatter. A
test with the target agent is optional, because it costs tokens: the maintainer
decides, and the PR says whether one ran_

## Environment

This repository ships a `.envrc` for direnv. Run `direnv allow` once after
cloning; direnv then loads the Nix flake dev shell automatically on every
directory change (`.envrc` runs
`use flake . --accept-flake-config --no-pure-eval`). Without direnv, enter
the same shell manually with `nix develop`.
