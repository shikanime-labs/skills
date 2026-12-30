# Pitfall Recipes

## Contents

- [Dual-clone discipline (`.hermes/skills` vs
  `~/Source/Repos`)](#dual-clone-discipline-hermesskills-vs-sourcerepos)
- [Reused branch names land on the wrong
  branch](#reused-branch-names-land-on-the-wrong-branch)
- [`git checkout <path>` silently discards uncommitted
  edits](#git-checkout-path-silently-discards-uncommitted-edits)
- [Uncommitted working-copy clutter from prior
  sessions](#uncommitted-working-copy-clutter-from-prior-sessions)
- [Squashing into a protected branch](#squashing-into-a-protected-branch)
- [Recovering a commit after a bad
  reset](#recovering-a-commit-after-a-bad-reset)
- [Pre-existing defects found mid-unit](#pre-existing-defects-found-mid-unit)
- [GitHub additions count is real — never call it
  "context"](#github-additions-count-is-real--never-call-it-context)
- [Bash aliases in prose](#bash-aliases-in-prose)
- [Recovering from missing CLI tools (brew on
  macOS)](#recovering-from-missing-cli-tools-brew-on-macos)
- [`gh pr create` stdout is empty when PR is
  created](#gh-pr-create-stdout-is-empty-when-pr-is-created)
- [GitHub issue/PR bodies are free text — never 80-column
  wrap](#github-issuepr-bodies-are-free-text--never-80-column-wrap)
- [Kustomize ConfigMap/Secret not found — generator not in active
  overlay](#kustomize-configmapsecret-not-found--generator-not-in-active-overlay)
- [Two `patches:` blocks in a kustomization (app
  overlays)](#two-patches-blocks-in-a-kustomization-app-overlays)

## Dual-clone discipline (`.hermes/skills` vs `~/Source/Repos`)

The shikanime-labs/skills repository exists in two working clones:

- **Operational clone** — `~/.hermes/skills/` (read by `skill_view`,
  `skills_list`, and the live agent at runtime). This is what Hermes loads when
  you invoke a skill.
- **Source-of-truth clone** — `~/Source/Repos/github.com/shikanime-labs/skills/`
  (the canonical git repo where PRs are opened).

**Editing the wrong clone silently no-ops**: changes made in
`~/Source/Repos/...` are invisible to the running agent until they are either
pushed and pulled into `.hermes/skills`, or copied across. The reverse is also
true — local edits in `.hermes/skills` are lost on the next fetch/pull cycle.

Always verify which clone `skill_view` resolves to (check the `_source_path`
field in its output) before patching a skill's SKILL.md or evals. After editing
the source-of-truth clone, copy modified files to the operational clone (or push

- pull) so the agent sees the change immediately.

## Reused branch names land on the wrong branch

Reusing branch names across isolation sessions can land commits on the wrong
branch, especially when a previous session's working tree was not fully
cleaned. Before staging/committing: verify the current branch
(`git branch --show-current`) and the recent log (`git log --oneline -5`)
against `origin/main`. A stale checkout can silently switch between branches
when working trees overlap. Re-isolate — `git fetch origin` then
`git checkout -B <branch> origin/main` — if the target is wrong.

## `git checkout <path>` silently discards uncommitted edits

`git checkout origin/main -- .` reverts every tracked file to `origin/main`
and discards uncommitted edits across the whole tree without asking. Use
targeted `git restore --source <rev> -- <file>` recovery instead, and read
`git status` before and after to bound the damage.

## Uncommitted working-copy clutter from prior sessions

Working copies can accumulate changes from interrupted sessions, parallel
agents, or formatters that ran on files outside scope. When starting a new
task in an existing working copy, run `git status` first. Uncommitted
changes that are NOT part of the current task risk being accidentally
included in a `git commit -a` or an amend, polluting the commit with
unrelated files.

The correct isolation pattern for a new task in a dirty working copy:

1. `git log --oneline -3` — confirm the current branch and head.
2. `git status --porcelain --untracked-files=all` — see what's dirty.
3. If the dirty files are from prior sessions (e.g. `.github/workflows/*.yaml`
   from a `ef8ebb2a` pinact formatter commit), apply ONLY your task's files
   via targeted `git restore` / file write; do NOT blanket-`git add -A` —
   that merges everything.
4. Verify: `git diff --name-only` shows only task-scoped files before
   committing.

## Squashing into a protected branch

A protected branch (e.g. `main`) refuses direct pushes, so squashing work
into it is refused. The correct recovery when work lands on a protected
branch:

1. Point a working branch at the commit: `git checkout -B <branch> <commit>`.
2. Set the commit message: `git commit --amend -m "<message>"`.
3. Push the branch: `git push -u origin <branch>`; after a rewrite of a
   pushed head, `git push --force-with-lease origin <branch>`.

Do NOT delete the old pushed branch — that creates divergence on the remote.
The new branch push covers the intent.

## Recovering a commit after a bad reset

When a commit with important working-copy changes is accidentally discarded
(e.g. `git reset --hard HEAD^` without recording the hash first), the commit
is NOT lost immediately — it remains accessible via the reflog. Recovery:

1. Find the lost commit hash: `git reflog --all | grep <description>`.
2. Restore from it: `git restore --source <hash> -- <files>`
   This re-applies the tree state from that commit into the current working
   copy.
3. Commit with an explicit file list — `git add <file1> <file2> ...` then
   `git commit` — to avoid picking up foreign files from prior sessions or
   parallel agents.
4. Point a branch at it: `git checkout -b <branch>`.

The explicit-file-list commit pattern is safer than a blanket add when the
working copy may contain files from parallel agents — it commits only the
intended files regardless of what's dirty.

## GitHub additions count is real — never call it "context"

A PR's `+N` additions figure is actual added lines, not GitHub diff padding.
When a user reports `+380-27` on a PR you called "clean", recheck instead of
defending: `git diff --stat origin/main..HEAD` (vs base, not vs the old
branch), then compare the changed-file list against the
PR's stated intent. A large rewrite of one file (e.g. a 49-line config growing
to 402) inside a PR titled for a small change is scope creep — split it out
with a revert PR that keeps only the intended hunks. The `configuration.nix`
machine-template migration rode along this way and needed a revert after merge.

## Bash aliases in prose

Shell aliases defined in `AGENTS.md` or the user's shellrc (e.g. `$K` for
`kubectl --context nishir-k8s-operator.taila659a.ts.net`) are expanded by
the shell in code fences, but NOT in raw prose. When writing a PR body or
commit message with code examples, use the full command or a clear note that
the alias must be substituted. Prefer expanded commands — they are more
readable for reviewers who do not share the alias definition.

Example (body prose — should be expanded):

```text
Use `$K -n longhorn-system get pods` to check pod health.
```

→ use:

```text
Use `kubectl --context nishir-k8s -n longhorn-system get pods` to check pod
health. (Context shortened here; the rule is: spell out the full command.)
```

Code fences are fine with `$K` — the alias is expanded by the shell at run time.
Prose is NOT — it is shown as literal text to the reader.

## Recovering from missing CLI tools (brew on macOS)

A `command not found` error on macOS is almost always a missing Homebrew
package. The recovery pattern (verified on `honcho`, `gh`, etc.):

1. **Identify the package:** `brew search <tool>` (e.g. `brew search honcho`)
or `which <tool> 2>/dev/null` to confirm absence.
2. **Install:** `brew install <package>` — the formula name is usually the tool
   name (e.g. `honcho`, `gh` on macOS). Some tools use formula
   names that differ from the binary (e.g. `git` → `git` package; check
   `brew info` for the exact formula name when ambiguous).
3. **Verify:** `<tool> --version` or `which <tool>`.

On Linux, try `apt list --installed 2>/dev/null | grep <tool>` or
`which <tool> 2>/dev/null`; if absent, `sudo apt install <package>`.

**Do NOT add installation instructions to skill bodies or session memory.**
Environment-dependent failures (missing binaries, fresh-install errors,
post-migration path mismatches, unconfigured credentials) are transient
and per-machine. A skill that teaches "if X is missing, install Y" hardens into
a persistent self-imposed constraint that breaks when the environment changes
or the tool is pre-installed. The recovery recipe is already short enough to
run each time — document the pattern in pitfalls or a session note, not a
skill instruction.

## `gh pr create` stdout is empty when PR is created

`gh pr create` with `--body` as a JSON argument (e.g. via `json.dumps()`) may
return empty stdout while the PR is created successfully. The graphql error
"A pull request already exists" can also appear as the only output.

- If `gh pr list` confirms the PR was created despite empty stdout, the
  operation succeeded. Do not retry.
- For CI-triggered PRs (e.g. `manifests` repo where CI does not auto-trigger
  on PR open), after `gh pr create` confirm CI runs via
  `gh run list --branch <branch> --repo <org>/<repo>`. If empty, trigger
  manually: `gh workflow run Integration --ref <branch>` then
  `gh run watch --exit-status`.

## GitHub issue/PR bodies are free text — never 80-column wrap

The user corrected a recurring defect: agents wrapped issue/PR body text at
~80 columns (hard line breaks every N chars), producing awkward GitHub bodies.

Root cause: the global "wrap Markdown at 80 columns" rule in `AGENTS.md` and
the `sks-dev` Formatting section reads as applying to ALL markdown,
including GitHub bodies. It does NOT — committed repo Markdown (SKILL.md, docs,
README) wraps at 80; GitHub issue/PR bodies are free text.

Escape (per `sks-issue`, `sks-pr`):

- Write issue/PR bodies as natural prose paragraphs — no line wrapping, no hard
  line breaks at a column width. A blank line separates paragraphs; everything
  else renders as-is.
- Never run `nix fmt` / `mdformat` over a body; those tools enforce an
  80-column wrap that does not belong on GitHub.
Bodies stay unwrapped natural prose under whatever headings the queried
template defines; with no template at any location, the fallback shapes in
`sks-edit` references/github-text.md are the only
structure, and the paragraph text under them stays unwrapped.

## Kustomize ConfigMap/Secret not found — generator not in active overlay

An overlay references a ConfigMap/Secret by name (volume mount, `envFrom`,
`valueFrom`) but the `configMapGenerator`/`secretGenerator` producing it
lives in a DIFFERENT overlay. When overlays stack (`base → nishir →
nishir-tailnet`), generators in a parent are invisible to the child unless
the child redeclares them. The pod fails:

```text
MountVolume.SetUp failed for volume "X" : configmap "Y" not found
```

Diagnosis: (1) which overlay does Flux reconcile (`ks.yaml` → `path:`)?
(2) find the reference in the render (`kubectl kustomize <path>`); (3) grep
that overlay chain's kustomizations for a generator with that name; (4) if
absent, add one in the ACTIVE overlay. Generators in a parent produce
`<name>-<hash>` names a child cannot reference by short name — generate in
the same overlay that consumes, or rewrite the reference via patch. Pin the
image while there:

```yaml
configMapGenerator:
  - name: <name>                    # matches the Deployment's volume/secretRef
    files:
      - <config-file>
images:
  - name: <image-name>
    newName: <registry>/<repo>
    newTag: <tag>@sha256:<digest>
```

## Two `patches:` blocks in a kustomization (app overlays)

App overlay kustomizations often carry TWO separate `patches:` entries — one
for routing (`patches-httproute.yaml`), one for network policy
(`patches-netpol.yaml`). Do NOT merge them into one block: two map keys
named `patches:` is a YAML duplicate-key error. Correct shape:

```yaml
resources:
  - ../nishir
  - gatewayclass.yaml
namespace: shikanime
patches:
  - path: patches-httproute.yaml
patches:
  - path: patches-netpol.yaml
    target:
      name: <app>
      kind: NetworkPolicy
```

(This is distinct from a single `patches:` entry in other files; the pitfall
is app overlays where routing and networking patches coexist.)

## Pre-existing defects found mid-unit

Implementation sometimes reveals a defect that predates the unit (broken
anchor, dead reference, wrong command). The unit never absorbs it silently
and never works around it:

1. File an upstream issue (`sks-issue`) with the evidence.
2. Fix it as its own stacked link (new worktree, then `sks-pr`) — same stack
   as the current unit when the unit depends on it, otherwise the next link
   off `main`; never a hidden hunk inside the current PR's diff.
3. Do not leave it behind: an issue recorded without the stacked fix is an
   open loop, not a disposition.

A correction to a pushed PR is a **child commit**, never a rewrite — the
pushed head already carries green checks and a review request. Same PR,
same branch, fast-forward push: commit on top, then `git push -u origin
<branch>`. Restoring a wrongly-deleted hunk in that child is `git restore
--source <base> -- <file>`; name the file — a bare `.` resets the whole
tree (`sks-commit` `references/git-recovery.md`).
