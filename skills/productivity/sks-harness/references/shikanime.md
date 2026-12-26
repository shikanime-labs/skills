# Shikanime Org Conventions

The one common rules file for work in the shikanime orgs. Every skill reads
it for the facts below; a skill's own `references/shikanime.md` holds only
what is specific to that skill, and wins where the two differ. Add a rule
here when a second skill needs it, never as a copy.

## Scope and language

- Orgs: `shikanime-labs` (infrastructure, config, catalog repos),
  `shikanime-studio` (CI actions, shared tooling) and `shikanime-x`. Work
  runs against repos of these orgs; validate the target repo before writing,
  and outside them confirm it with the user first.
- Artifact language: titles, bodies, and comments are written in English;
  keep repo values (labels, milestones, field options) exactly as stored.
  The cloud-pi-native issue templates are French — never carry them, or
  their headings, into these repos.
- Working doctrine: long-term solutions over short-term fixes — fix the
  root cause, never land a tactical patch that accrues debt. No hard SLA
  constraints: correctness and durability outrank turnaround time; take the
  time to do it properly.

## Checkouts and remotes

- Checkouts live at `~/Source/Repos/github.com/<org>/<repo>`. Worktrees are
  siblings of the checkout (`../<repo>.<unit>`), never subdirectories. The
  catalog checkout is mirrored at `~/.hermes/skills`.
- Remote split: `nix-containers` checks out under `shikanime-labs` while its
  gh remote is `shikanime-studio` — the gh remote is canonical. Git pushes
  over ssh (`git@github.com:<org>/<repo>.git`), `gh` reads over https.
- The checkouts are a read-only REFERENCE surface and routinely lag
  `origin` by dozens to hundreds of commits (worktrees also hold stale
  side branches). A grep over the working copy answers "what was true when
  this clone was last touched", not "what remains": fetch first and measure
  residue against `origin/main` — `git fetch origin && git grep -n
  '<pattern>' origin/main -- <paths>` — before declaring any reference
  remaining, or the plan re-cuts units for work another session already
  landed. Cross-check every "still present" hit against the merged PR
  that claims to have removed it (`gh pr list -R <org>/<repo> --state
  merged --search '<topic>'` — pass `-R` or gh cannot select the
  repository).
- Toolchain: git + `gh` (pass `-R <org>/<repo>` when gh cannot select the
  repository); `nix` for NixOS-class repos.

## Commits

- Plain capitalized title and labeled body, per `sks-commit`; the Automata
  co-author trailer (`Co-authored-by: Automata
  <automata@shikanime.studio>`) rides every commit by default.
- `Signed-off-by` wherever a hook or ruleset requires it: gitlint CC1 on
  `manifests` and `skills`. `manifests` also requires a body (B6), and full
  URLs in `Related:`.

## Branches and pull requests

- `main` is protected across the orgs: push working branches to `origin`
  and land by PR; a direct push needs explicit user authorization.
  Rulesets-backed repos (e.g. `manifests`) read as unprotected via the
  classic endpoint — detect via rulesets.
- One PR per repo and unit, base `main`. The issue link is Development
  metadata (`addCloseIssueReferences`), never a body keyword.
- Request no reviewer at opening: CODEOWNERS does; `sks-triage` requests one
  only when a PR carries none.
- Default assignee on issues and PRs: `yorha-operator` where eligible. The
  role is participation, not ownership of the work.
- The `gh stack` extension is removed in the org; plain `gh pr` for stacking
  and landing alike.

## Approval and landing

- The org "Landing protections" ruleset requires a code-owner review, so
  nobody approves their own PR. A verbal `lgtm` from the operator authorizes
  an APPROVED review from the account that is NOT the PR author; it does not
  replace that review.
- Then land in dependency order with `gh pr merge --squash
  --match-head-commit <sha>`. `--admin` never satisfies a code-owner
  review. Queue, gates and identities: `sks-land`.

## Discussions

Disabled on every repo of `shikanime-labs` and `shikanime-studio` except
`shikanime-studio/.github`, the only cross-repo and org-level RFC surface.
