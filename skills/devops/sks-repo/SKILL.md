---
name: sks-repo
description: >-
  Use when creating a new org repo: apply the 5-ruleset protection template,
  bootstrap the devlib devenv scaffold, and tag v0.1.0.
version: 0.2.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - repo-bootstrap
      - rulesets
      - devlib
    related_skills:
      - sks-dev
      - sks-harness
platforms:
  - linux
  - macos
---

# Repo Bootstrap

For org-specific conventions (template repo, scaffold donors, commit
trailer values), read `references/shikanime.md` when operating in a
shikanime org.

Create a new org repo end to end: GitHub repo with the standard 5-ruleset
protection template, devlib-based devenv scaffold, generated CI, and an
initial semver tag.

## When to Use

- "Create a repo in the org" / "bootstrap a new repo with rulesets."
- An org repo exists but is empty and needs the standard scaffold.

Don't use for routine feature work in a repo that already runs the dev
loop: that work goes through `sks-dev` instead of running a bootstrap.

## Prerequisites (probe first, report blockers)

- An org-member account — confirm the active login (the read:
  `references/github.md`).
- Resolve the repo's OWNER ORG before probing anything: a repo name taken
  from a tracker issue can live in a sibling org (probe the repo across
  the orgs the account is in; the first that answers wins — the reads:
  `references/github.md`). Org membership does NOT imply repo admin — the
  repo-level admin permission must read true PER REPO (ruleset
  create/delete and ref writes need it); an admin on other repos of the
  same org can still read admin=false here.
- jj signing configured (`jj config get signing.backend` → `ssh`); the Main
  protections ruleset enforces signed commits.
- The repo may already exist (possibly empty): a size read of `0` means
  empty (the read: `references/github.md`).

## Procedure

Track the bootstrap in the execution ledger: one entry per procedure step,
marked complete only when the step's gate has passed and its readback is in hand
(rulesets byte-compared, PR merged, tag pushed), and marked skipped with a
reason when a step does not apply — the ledger is the execution record; status
prose only reports outcomes. Read `sks-task` for the ledger toolset of the
harness in use.

1. Apply the 5-ruleset template. The canonical payloads live on any
   already-protected repo in the org
   (org examples in
   `references/shikanime.md`). Fetch each ruleset by id — the list
   endpoint omits the rules — strip the server fields, and POST to the
   target (the fetch, the field list and the rule identifiers:
   `references/github.md`). The five, in creation order:

   - `Main branch protections` (branch, `refs/heads/main`): linear
     history + signed commits.
   - `Landing protections` (branch, `refs/heads/main`): code-owner review,
     last-push approval, extra approval for unattributed changes, thread
     resolution, squash/rebase only, 0 required approvals.
   - `Enforce branch naming` (branch, `refs/heads/*`, exclude
     main/master/release-*): the branch-naming regex. The regex is long;
     fetch the exact pattern from the template repo
     rather than retyping it. Scope includes to `refs/heads/*` — see
     Pitfalls (an all-refs target blocks tag pushes).
   - `Enforce tag naming` (tag, `refs/tags/*`): `vX.Y.Z` only.
   - `Copilot review for default branch` (branch, the default-branch ref
     filter): no deletion, no non-fast-forward, Copilot code review.

   Hand-writing a payload instead of copying a template: repository
   rulesets take `conditions` as an OBJECT, not the array form org-level
   rulesets use — the minimal variant, the shape and the refusal text
   are in `references/github.md`.

   Verify by re-fetching each id and byte-comparing enforcement,
   conditions, rules and bypass actors against the template.

2. Scaffold the repo content. Copy from the org's most minimal devlib
   consumer (donor example in
   `references/shikanime.md`): `flake.nix` (devlib inputs,
   flake-parts,
   `devenv.shells.default` importing `devlib.devenvModules.git`, `.nix`,
   `.shell`, org-specific modules), `.envrc` (`use flake .`), plus org-standard
   `SECURITY.md` and `CODE_OF_CONDUCT.md` (hand-authored, NOT generated), and
  `.github/ISSUE_TEMPLATE/config.yml`:

   ```yaml
   blank_issues_enabled: false
   contact_links:
     - name: Question
       url: https://github.com/<org>/manifests/discussions
       about: Ask and answer usage questions in Discussions before opening an issue.
   ```

   The org-level `.github` default community health file does NOT cascade
   `blank_issues_enabled` — GitHub reads it only from the repo's own
   `config.yml`, so a repo without one still accepts blank issues.

3. Add the devenv.root fix. devlib's flake module sets
   `devenv.modules = [ ... ]`, which REPLACES devenv's default module list and
   drops the module that reads the `devenv-root` input. Compensate in-shell:

   ```nix
   devenv.shells.default = {
     devenv.root = builtins.getEnv "PWD";
     imports = [ ... ];
   };
   ```

   `toString ./.` is wrong — it resolves to the read-only /nix store copy and
   devenv then fails writing `.devenv/`. `getEnv "PWD"` requires impure flake
   evaluation; keep the donor repo's `.envrc` (`use flake .
   --accept-flake-config --no-pure-eval`) so `PWD` reaches the evaluator
   under direnv.

4. Stage the scaffold, then activate direnv and generate. Track all
   scaffold files BEFORE `direnv allow` — direnv evaluates the flake on
   activation and nix evaluates the git tree, so an untracked `flake.nix` is
   invisible (error: "not tracked by Git"). In a jj colocated repo
   `jj file track <paths>` is the staging equivalent; in a plain git clone use
   `git add`. The user directive: use direnv like other repos, not bare
   `nix develop`:

   ```bash
   # or in a plain git clone: git add -A
   jj file track flake.nix .envrc SECURITY.md CODE_OF_CONDUCT.md
   direnv allow
   eval "$(direnv export bash 2>/dev/null)"
   devenv tasks run devlib:license:install
   devenv tasks run devlib:gitignore:install
   devenv tasks run devlib:renovate:install
   devenv tasks run devlib:github:workflows:install
   ```

   Turn off automatic issue closing before the first merge: it defaults
   on, and a merged linked pull request would then close its issue before
   the ledger is verified — issues here close deliberately. No API
   covers the setting (REST, GraphQL, and the CLI all omit it), so the
   settings checkbox is the only read/write path: click it in the UI, or
   drive the settings page over CDP when the browser exposes a debug port
   (the click path and the full procedure:
   `references/autoclose-cdp.md`). The same recipe covers backfill sweeps
   over existing repos — #301's org-wide pass ran on it.

5. Land via PR (never direct to main). Branch `feat/<slug>` (branch-naming
   ruleset), commit with the Automata co-author trailer + `Signed-off-by`
   (value per `references/shikanime.md`), push, open the PR from the
   pushed branch (the create command: `references/github.md`). Track
   files only AFTER `.gitignore` exists — the
   devenv run drops `.direnv/` and `.devenv/` caches plus a
   `.pre-commit-config.yaml` symlink that must not enter the commit
   (gitignore covers them only if it landed first).

6. Merge — expect the review gate. CI green is necessary but the Landing
   protections require an approval from someone other than the last pusher;
   even an admin merge fails on that gate (the merge command and the
   refusal text: `references/github.md`). Surface the gate to the user for
   a human approval. Only if the user explicitly authorizes an exception,
   temporarily delete + recreate the Landing ruleset with review
   requirements off (the update call is refused for classic tokens — use
   delete + recreate), merge, then restore the exact template ruleset and
   byte-verify. After the merge reads live, flip the bootstrap PR's board
   card to `Done` (`sks-project`) — the new repo's issues and PRs board
   on Shikanime Studio from here on.

7. Tag. On merged main, push a signed annotated tag via git — jj tag
   pushes get declined by the rules (pre_receive violations):

   ```bash
   git fetch origin main
   git tag -s v0.1.0 -m v0.1.0 origin/main
   git push origin v0.1.0
   ```

   The tag-naming ruleset accepts only `vX.Y.Z` (the exact pattern:
   `references/github.md`).
   If a tag name was ever rejected mid-push, GitHub can hold a phantom
   "immutable release" server-side that permanently blocks that exact tag
   (ruleset removal does not clear it) — skip to the next patch version
   instead of retrying.

## Pitfalls

- **An all-refs target on the branch-name ruleset pattern-matches tags as
  branches.** A branch-naming ruleset targeting every ref makes each tag
  push fail, because tag names like `v0.1.0` don't match the branch
  regex, and excluding the tag refs is rejected as an invalid target
  pattern; the fix is to scope includes to `refs/heads/*` and, on the tag
  ruleset, `refs/tags/*`. When replicating from a template repo, rewrite
  these conditions rather than copying them verbatim (the error texts:
  `references/github.md`).
- **Ruleset APIs need a public repo on the free plan.** Both repo-level and
  org-level ruleset endpoints refuse private repos (org rulesets need
  Team). Bootstrap order: create the repo public, or defer rulesets until
  visibility flips.
- **devlib `*:install` tasks may not exist on the minimal consumer** —
  `devenv tasks run devlib:license:install` etc. return TaskNotFound, and
  `devenv tasks` has no `list` subcommand to probe names. Fallback: copy
  the generated artifacts (LICENSE, .gitignore, renovate.json, workflows,
  .pre-commit-config.yaml) from the reference repo; they are deterministic
  outputs.
- **Empty repo default-branch deadlock.** An empty repo has no `main`; the
  first pushed branch becomes the default branch and immediately falls under
  the default-branch rulesets (non-fast-forward, deletion) — it can then be
  neither rewritten nor deleted. Push the signed "Initial commit" to
  `feat/bootstrap`, create `refs/heads/main` at that sha via the refs API,
  flip the repo's default branch to it, delete the stale branch, then
  re-push the feature branch on top of the Initial commit (the calls:
  `references/github.md`).
- **Ruleset updates are refused for classic tokens** even with
  `admin:org` — the update call is denied while create and delete work.
  Route all ruleset changes through delete + recreate.
- **A refused ruleset create has four distinct causes — probe in this
  order before rewriting the payload** (the status codes and probe calls:
  `references/github.md`). (1) wrong identity: a second keyring identity
  that cannot see the repo reads identically to a schema bug. (2) token
  lacks the repo: GET the repo under that token — a missing-access answer
  carries NO SSO header, an SSO-pending grant shows it. (3) free-plan
  private repo. (4) payload schema — the refusal names the offending
  property, usually the `conditions` object/array mix.
- **Never build an output filter by shell interpolation** — a repo
  name interpolated raw into the expression breaks jq parsing, which
  surfaces AFTER the write already succeeded and reads like a failed
  apply. Print the write's id plainly, then verify with single-quoted
  expressions.
- **The ruleset LIST endpoint omits the rules** — fetching the list and
  comparing shows false MISMATCH for everything. Fetch each ruleset by id for
  verification.
- **`nix develop` directly fails** in flake-mode devenv ("was not able to
  determine the current directory") unless `devenv.root` is set; and even set,
  direct `nix develop -c devenv tasks run` re-resolves the store path. Always
  go through direnv (`use flake .` in `.envrc`), which exports
  `DEVENV_ROOT` correctly.
- **Deleting a branch that has an open PR auto-closes the PR** — reopen by
  creating a new PR; the old one stays CLOSED.
- **The auto-close setting is UI-only — drive the checkbox via CDP.** No REST,
  GraphQL, or CLI field exists; the settings checkbox is the only
  read/write path. When the operator's browser exposes a debug port, the
  full shell recipe — tab discovery, the websocket connect, label-regex
  locate, scroll-then-click, fresh-navigation verify, backfill sweep
  shape — lives in
  `references/autoclose-cdp.md`. Plain `curl` cannot read the state.

## Verification

Read every condition back before reporting; the commands live in
`references/github.md`:

- Rulesets: 5, all active, byte-equal to the template.
- CI green on the bootstrap PR.
- PR merged, tag `v0.1.0` exists.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-dev` — the loop this bootstrap feeds into (workspace, commit,
  PR, land).
- Generated workflows land as rendered YAML; behavior changes go to the
  devlib generator, not the repo.
