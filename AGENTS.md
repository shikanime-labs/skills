# Skills

A curated catalog of self-improved agent skills for Hermes, Mistral Vibe,
dsh, and Claude Code agents. Each skill lives in its own
directory with a `SKILL.md`.

**Languages:** Markdown (`SKILL.md`), Python (skill scripts, `tests/`)

## Start here

Agents load these files and do what they say. A wrong sentence here is repeated
by every agent, in every repository.

1. Start from the newest `main`:

   ```sh
   git fetch origin
   git switch -c fix/<short-name> origin/main
   ```

   The name starts with `feat/`, `fix/`, `docs/`, `refactor/`, `test/`, `ci/`,
   `build/`, `perf/` or `chore/`, in small letters. GitHub refuses others.
   Without a network, start from what you have, and name that commit.

2. Get the tools with `direnv allow`, once, or with
   `nix develop --accept-flake-config --no-pure-eval`. When one tool is still
   missing, borrow it: `nix shell nixpkgs#<tool> -c <command>`.

3. Read `docs/authoring-practices.md` before you write or change a `SKILL.md`. It
   says what belongs in a skill, and what to leave out.

4. Look before you write. Search the name with `git grep -n "<name>"`, read the
   whole file, then the closest file that does the same job, and copy its shape.

5. Change only what the task asks for. One pull request has one subject.

6. Run [Check](#check). Then read your own `git diff` once more.

7. Open the pull request, and stop there. A person decides on the merge.

**When you are not sure:**

- Never make up a name, an option, a version or a path. Look it up in this
  repository or in the documentation of the tool. If you can't find it, say so.
- The same check fails twice for the same reason: stop. Report the command, its
  last lines and what you tried.
- The files don't look as the task or this file says: trust the files, and say
  what differs.
- Write only what you ran and saw. "Not checked" is a good answer.

## Find the file

| To change | Look in |
| --- | --- |
| what an agent does, step by step | `skills/<category>/<skill>/SKILL.md` |
| commands for GitHub, or for one tool | that skill's `references/<tool>.md` |
| a rule for all our repositories | `skills/productivity/sks-harness/references/shikanime.md` |
| a script of a skill | that skill's `scripts/`, with its test in `tests/` |
| a Hermes profile | `profiles/<name>/` |
| the list of skills | `README.md`, `skills.json` and `package.json` |

A rule about one repository doesn't go here. It goes in the `.agents/skills/` of
that repository.

## Check

```sh
nix fmt               # run it again: the second run changes nothing
nix flake check --accept-flake-config --no-pure-eval
python3 skills/autonomous-ai-agents/sks-curate/scripts/catalog-audit.py
```

The second one runs the tests too. To run only those, faster:

```sh
nix shell nixpkgs#uv nixpkgs#python315 -c sh -c \
  'uv run --locked --python "$(command -v python3)" pytest'
```

The audit must say `0 with issues`. A note is only a hint.

## Commit and pull request

```text
Say what changes, capitalized, at most 72 characters

Why it was needed, and what someone would not see in the diff. Lines of at
most 80 characters.

Related: #12
```

- Commit with `git commit -s`. It adds the `Signed-off-by` line, and the Git
  hook refuses a commit without it. No `feat:` or `fix:` before the title. An
  agent adds one `Co-authored-by` line below it, with its own name, and what else
  its tool asks for.
- A hook refuses the commit: fix what it names. Never use `--no-verify`.
- Push with `git push -u origin HEAD`, then `gh pr create --base main`. The
  title is the commit's. The body says why, what changes, what restarts or moves
  when it's merged, and which checks you ran.
- A draft skips nearly all checks. Mark it ready before you trust a green result.
- `main` needs green checks and goes through the merge queue. No approval is
  needed, but a person says yes to each merge.
- A bot never answers comments. When you review its pull request, give the verdict
  at once: approve a clean one, and fix or close a broken one.

## Ask first

Do none of these without a clear yes in this task:

- Merge, push to `main`, force-push to a branch that isn't yours, or go around a
  required check.
- Delete data, or something that only looks unused. It may be kept on purpose.
- Remove or rename a skill. Profiles and other skills load it by name.
- Test a skill with an agent. It costs tokens. Say in the pull request whether
  one ran.

## Never

- Commit a secret, or print one, not even a part of it.
- Write down an incident, a private repository or a detail about a person. This
  repository is public.
- Copy a rule that another skill has. Point to it.
- Write a script in anything but Python, with the standard library only.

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

## Adding a New Skill

1. Create a directory under the Hermes category matching what the skill
   operates on — categorization table and tie-breakers in
   `docs/authoring-practices.md`
2. Write a `SKILL.md` following the
   [skill authoring](https://hermes-agent.nousresearch.com/docs) format and
   `docs/authoring-practices.md`
3. Add the skill to the catalog table in `README.md` and both manifests
   (`skills.json`, `package.json` `agents.skills`)

## Releases

Release tags are signed and annotated: `git tag -s vX.Y.Z`, then
`git push origin vX.Y.Z`. Only with a yes.

## Learn more

- [Agent workflow](docs/agent-workflow.md)
- [Development lifecycle](https://docs.shikanime.studio/contributing/lifecycle):
  from an idea to what runs
- [Checks](https://docs.shikanime.studio/contributing/ci): what GitHub runs, and
  when
- [Fix a failed check](https://docs.shikanime.studio/contributing/fix-a-failed-check)
