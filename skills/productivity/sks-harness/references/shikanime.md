# Shikanime Org Conventions

The one common rules file for work in the shikanime orgs. Every skill reads
it for the facts below; a skill's own `references/shikanime.md` holds only
what is specific to that skill, and wins where the two differ. Add a rule
here when a second skill needs it, never as a copy.

## Scope and language

- Orgs: `shikanime-labs` (infrastructure, config, catalog repos and the shared
  CI actions), `shikanime-studio` (public sites and apps) and `shikanime-x`. Work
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

- Checkouts live at `~/Source/Repos/github.com/<org>/<repo>`. Worktrees go
  where the harness puts them (`references/worktree.md`); only one made by hand
  sits beside the checkout. The catalog checkout is mirrored at `~/.hermes/skills`.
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
- Keep a PR small enough that its point fits in one sentence. A reader who
  asks for the point needs a smaller PR, not a longer body. How to cut one:
  `sks-pr` `references/split.md`.
- Stack dependent PRs with the `gh stack` extension (`gh-stack`), installed
  through Home Manager. The older `ghstack` tool is dropped: never add it back.
- Request no reviewer at opening: CODEOWNERS does; `sks-triage` requests one
  only when a PR carries none.
- Default assignee on issues and PRs: `yorha-operator` where eligible. The
  role is participation, not ownership of the work.
- A relief that is meant to disappear, such as a temporary patch on a cluster,
  is applied by hand and reported. Anything that must last is a PR.

## Issues

- Repos ship no issue templates of their own. The org forms are in
  `shikanime-labs/.github` under `.github/ISSUE_TEMPLATE/`: `BUG-REPORT`,
  `EXPERIMENT`, `IMPROVEMENT` and `TASK`. Blank issues are off, so read the form
  and use its headings. Issue fields: `sks-triage` `references/issue.md`.

## Approval and landing

- Read the rulesets of the repo before a landing, because they differ. The
  main `shikanime-labs` repos (`machines`, `manifests`, `devlib`,
  `dotfiles`, `skills`) need green checks and the merge queue but no
  approval; the operator's word to merge is still required. Other repos may
  require a code-owner review: nobody approves their own PR there, and a verbal
  `lgtm` from the operator authorizes an APPROVED review from the account that
  is NOT the PR author; it does not replace that review.
- A role that can bypass a ruleset is not permission to do so. Ask for each PR.
- Ask once, for everything the landing needs: name the PRs, the account that
  posts the approval, and what restarts or changes when they land. The yes
  covers those PRs and that content. A PR they did not name, or one whose
  design changed since, needs its own.
- "Merge" means onto `main`, never into the PR below.
- Independent PRs that are approved go to the queue together. Do not wait for
  one to land before queueing the next.
- A migration is approved as a whole stack and landed together. A merge queue
  may still land it in parts, so each layer leaves the repo working; when one
  cannot, that migration is a single PR.
- Then land in dependency order with `gh pr merge --squash
  --match-head-commit <sha>`, or per "Stacks" in `sks-land`
  `references/landing-gates.md`. `--admin` never satisfies a code-owner
  review. Queue, gates and identities: `sks-land`.

## Changing a tool or a service

- Keep a tool's default unless something justifies the difference, and say
  what in the commit. Delete a setting that repeats a default.
- Prefer the official operator, image, chart or dashboard, even when another
  one does more.
- A migration changes how a thing runs, not what it is: hostnames, exposed
  names and accounts stay.
- Prove a refactor by comparing the evaluated or rendered output before and
  after. "No difference" is the result to report.
- Agent rules have two homes. A workflow that is the same in every repo belongs
  in this catalog. How to work in one repo belongs in that repo's
  `.agents/skills/`; read its `<repo>-change` skill before editing there. Keep
  no `.claude` folder in a repo. `AGENTS.md` holds the short path that a small
  model can follow without either, and points to them. Layout and names:
  `sks-edit` `references/skill.md`, Repo-local skills.
- An embedded script with real logic is Rust, inline in the Nix file, with
  `pkgs.writers.writeRustBin` and its defaults. One-line wrappers stay shell,
  and scripts that ship in a skill stay Python. Look for a community tool or a
  NixOS option first.

## Knowledge base

- It is an Obsidian vault of plain Markdown files: `~/Documents/Obsidian Vault`
  in the cluster's agent pod, `~/Sync/Obsidian` on the workstations. Other hosts
  have no copy: put the note in the report instead.

- Write only in these folders. The rest of the vault is personal: leave it
  alone, and do not create a folder for agent memory or activity logs.

  | What | Folder |
  | --- | --- |
  | research and comparisons | `Notes/Research` |
  | a running project | `Notes/Projects` |
  | a list of places | `Notes/Places` |
  | links to sources | `Bookmarks/Research/<field>`, `Bookmarks/Projects/<field>` |

- `Notes` and `Bookmarks` are separate vaults, so a wikilink works only inside
  its own. Read the `Index.md` of the vault first, and update it with every note
  you add.

- A note carries the properties `date` and `tags`.

- Every change, deletions included, syncs to all devices within minutes. Delete
  or move notes only on the operator's word.

- The vault is private and these repositories are public. Never copy from it
  into a repository, an issue or a pull request without a yes.

## Discussions

Disabled on every repo of `shikanime-labs` and `shikanime-studio` except
`shikanime-studio/.github`, the only cross-repo and org-level RFC surface.

## Identities

The switch itself: `references/identity-switch.md`.

- Operator identity and default active account: `shikanime`.
- Agent identity for automation, pushes, and PR posts: `yorha-automata`.
- `sks-land` Gate 2 posts the approval as `yorha-operator`; locally that is
  the `yorha-automata` account — switch to it, confirm, post, restore
  `shikanime` immediately after.
- Both accounts authenticate on `github.com` on the workstations running the
  dev loop; `gh auth status --hostname github.com` lists them. On an agent
  host the active default is the agent account, so the switch runs from the
  agent account to the operator there; always confirm the active account
  rather than assuming the workstation default.
- The agent account is pull-only on some repos (e.g.
  `cloud-pi-native/console`): any write there — resolve thread, request
  reviewer, re-trigger run, queue — is a switch to the operator.
