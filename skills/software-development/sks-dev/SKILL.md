---
name: sks-dev
description: >-
  Use when running the local dev loop in a target org's repos: branching in a
  fresh git worktree, push-to-origin, branch tracking, and landing via a
  plain PR merge or direct push.
version: 0.15.2
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-comment
      - sks-commit
      - sks-delegate
      - sks-discussion
      - sks-edit
      - sks-gc
      - sks-issue
      - sks-issue-refine
      - sks-land
      - sks-plan
      - sks-pr
      - sks-pr-ready
      - sks-project
      - sks-review
      - sks-swarm
      - sks-task
      - sks-triage
  hermes:
    tags:
      - git
      - workflow
    related_skills:
      - sks-plan
      - sks-iterate
      - sks-review
      - sks-task
      - sks-delegate
      - sks-swarm
      - sks-commit
      - sks-pr
      - sks-land
      - sks-converge
      - sks-harness
      - sks-comment
      - sks-discussion
      - sks-edit
      - sks-gc
      - sks-issue
      - sks-issue-refine
      - sks-pr-ready
      - sks-project
      - sks-triage
platforms:
  - linux
  - macos
  - windows
---

# Dev Workflow

End-to-end local dev loop for the target org's repos: branching, pushing to
`origin`, branch tracking, landing (PR vs direct push). Environment facts
(org identity, repo paths, toolchain, branch protection, push policy, pre-work
probes) live in `sks-harness` and its org references — read it when
operating in any target-org repo. Cloud-pi-native console repo facts live in
`references/cloud-pi-native.md` — read it when working in the
cloud-pi-native/console repository. Deep recovery recipes live in
`references/` behind the load conditions in "Pitfalls".

## Plan lookup

Before working an item, read the `sks-plan` that produced it: the plan owns
Start and Target dates — never replace them with a guess. No plan: say so and
route the item back to `sks-plan` before proceeding.

## When to Use

- "Start working on a repo of the org" — end-to-end dev loop from discussion
  to landing.
- "Push to origin and land this PR" — landing path per `sks-land`
  (branch protection, stack).
- "Recheck a stacked PR before landing it" — re-read every link's live merge
  state; rebase a conflicting link onto the new base.
- "Isolate this one unit in a clean worktree" — `sks-delegate` (concurrent WIP
  must not fold in).
- "Fan out this work into parallel streams" — `sks-task` parallel split.
- "Distribute across a cluster of agents" — `sks-swarm` (A2A routing).
- Assumption validation gate fails — probe and report blockers before work.

## Coordination ladder (stack → async → swarm)

Pick the coordination tool by unit count and infrastructure before branching;
the ladder takes the minimum tool that fits:

| Situation                          | Tool        | Shape                                  |
| ---------------------------------- | ----------- | -------------------------------------- |
| One unit (always, even trivial)    | `sks-delegate` | fresh git worktree based on            |
|                                    |             | `origin/main`, branch scoped to it     |
| N parallel units, one repo         | `sks-task` | one worktree per unit; fix shared      |
|                                    |             | contracts before fan-out               |
| Units needing different machines   | `sks-swarm` | A2A routing by capability tag,         |
| or capabilities                    |             | machine, live runner pressure          |

Escalation is one-way: `sks-delegate` → `sks-task` → `sks-swarm`. Never
implement in the cloned checkout; never spin a swarm for one unit; never fan
out before the issue ledger is settled.

Before picking up any unit, read the org's board
(`sks-project`), pass its admission gate, and take the next card from the
rightmost active column — the board is the tactical plan; this ladder only
picks the coordination tool for the unit you already have.

## Lifecycle (ordered phases; gates in **bold**)

| #   | Phase                                        | Owner                | Gate                  |
| --- | -------------------------------------------- | -------------------- | --------------------- |
| 0   | Discussion (RFC) if unconverged              | `sks-discussion`     | entry                 |
| 1   | Issue: create → triage                       | `sks-issue`          | —                     |
| 2   | Refine issue to convergence                  | `sks-issue-refine`   | **ledger settled**    |
| 3   | Branch + implement (fresh git worktree)      | `sks-delegate`          | **worktree created** |
| 4   | Commit (plain-English + org trailer)         | `sks-commit`         | **commit shape**      |
| 5   | Adversarial code review                      | `sks-review`      | **review gate**       |
| 6   | PR: ensure issue → open → triage             | `sks-pr`    | —                     |
| 7   | Land (squash merge via the PR)                | `sks-land`           | **branch protection** |
| 8   | Close issue deliberately (N of N)            | `sks-issue`          | **ledger discharged** |

Never skip triage (ledger unsettled), review, or the draft→ready flip
(`sks-pr-ready`).

Every phase transition also moves the linked issue's planning status —
the status write with the per-repo status ids, read back after the write
(mechanism: `sks-triage/references/issue-close.md`): `In progress` when
work starts, `In review` when the PR flips ready, and
`Done`/`Not planned`/`Duplicate` only through the deliberate close. A
change whose linked issue status did not move is an incomplete change —
the issue list must never lag the PR behind it.

The work board card is the state layer around these phases: read `sks-task` for
the board primitives and run the card lifecycle
there — a self-report is never
proof. When the harness has no board, degrade gracefully to the execution
ledger below.

Track the unit in the execution ledger: one entry per lifecycle phase, marked
complete only when the phase's gate has passed and the phase's work is done, and
marked skipped when the phase does not apply (e.g. phase 0 on an already-
converged discussion) — the ledger is the execution record; status prose only
reports outcomes. Read `sks-task` for the ledger toolset of the harness in use.

## Goal anchoring

Anchor a long multi-phase run to a goal when the harness provides a goal
tool. Create the goal from the driving issue or board entry, never from a
guess. The objective is the issue's acceptance as a checkable outcome.
Update the goal only on read-back evidence. Mark it complete only when
every requirement checks out. Without a goal tool, the execution ledger is
the record. Probe harness support via `sks-harness`.

## Pre-existing defects found mid-unit

A defect that predates the unit is never absorbed silently and never
worked around: file it (`sks-issue`), fix it as its own stacked link,
never as a hidden hunk in the current PR's diff. A correction to a
pushed PR is a child commit, never a rewrite. Full procedure:
`references/pitfalls.md`.

## Core rule: push to the org repo

Push working branches to `origin` — the cloned org repo. The gh remote is
canonical even when the local path says otherwise (the org remote split).
Operate at the org's standard repo checkout root (org path layout per
`sks-harness`, org references).

**Agent mode:** agent gh account holds org membership, pushes to `origin`,
opens PRs from `origin` branches, commits carry the Automata co-author
trailer (`sks-commit`).

## Worktree (every unit) + post-push verification

Every unit runs in a fresh git worktree based on `origin/main`
(`sks-delegate` owns the recipe; the cloned checkout is never the working
surface). After push, verify from it, and read the PR head with the repo
named explicitly (the head query lives in `references/github.md`; it must
equal HEAD):

```bash
git diff --stat origin/main..HEAD   # intended scope only
git status                          # clean tree; branch == pushed branch
```

## Validate assumptions before work — report unmet as blockers

Probe and RECORD each; an unmet requirement is a reported blocker, never a
silent scope change:

- `sks-harness` owns the gh identity and push-right probes
- git repo: `test -d .git` / `git status` → `git push -u origin <branch>`
  before the first push
- issue exists and is triaged (issue-first) — else `sks-issue` then
  `sks-triage`; an untriaged issue routes there before implementation
- NixOS repo: `nix` available (build-verify gate)

Report unmet requirements as
`BLOCKED: <requirement> — <evidence> — <recovery>`,
and park the unit's card on the board naming the block kind (board
primitives: `sks-task`, whose reference for the harness in use carries them).
Independent unblocked streams may fan out (`sks-task`) while the blocker is
surfaced.

## Branch discipline

- Branch off `main`: `fix/<slug>`, `feat/...`. Some repos protect `main`
  (org examples: `sks-harness`) — never commit there; land via
  PR.
- **Detect protection via rulesets, not classic branch protection** — the
  classic read is refused on ruleset-backed repos and misleadingly reads
  as "not protected"; the code-owner-review rule is what forces the
  admin squash merge, and gitlint CC1 rejects commits without
  `Signed-off-by`. Probe commands, rule names and org examples:
  `references/branch-protection.md` — read it when probing protection or a
  push/merge is rejected.

## Push flow

```bash
git remote add origin "git@github.com:<org>/<repo>.git" 2>/dev/null || true
git checkout -b <branch>                # brand-new branch FIRST, then push
GH_TOKEN=$(gh auth token --user <agent account>) \
  git push -u origin <branch>
```

Push under the agent account, never the approver's: the credential helper
follows the keyring's active account, which sibling sessions flip, and an
approver-token push poisons the push-actor set under
`require_last_push_approval`. `sks-delegate` step 3 carries the
`sks-harness` `scripts/push.py --push-as` variant.

Never trust a push success line: `Everything up-to-date` can print while
nothing moved, and a rewritten head lands only with `--force-with-lease`.
Verify the branch and PR head actually moved (`git branch -vv`; the PR
head read against the local commit is in `references/github.md`).
Recovery: `sks-commit` `references/git-recovery.md`.

An **unpushed** commit that went wrong is the cheapest undo:
`git reset --hard HEAD^` leaves the parent and branch untouched. Prefer it
over `restore` when the whole change is wrong; reserve `git restore
--source <rev> -- <file>` for partial undo, and always name the file.

Narrowing an already-pushed PR in place (drop a file/hunk, no new PR):

```bash
git restore --source HEAD^ --staged --worktree -- <file-to-drop>
git diff --stat HEAD^                       # ONLY intended files remain
git commit --amend -m "<same subject>"      # re-signs; branch follows HEAD
```

Then push the rewrite under the agent token: a rewritten head is not a
fast-forward, so use `git push --force-with-lease origin <branch>`.

After a multi-line block deletion, re-read the file: a trailing comment
anchor can get duplicated — remove the stray copy before pushing.

## Landing

- **PR (default):** `sks-pr` → push `origin`, create the PR from the
  pushed branch with the repo named explicitly (`<org>` is the repo OWNER,
  not the gh login), base `main` — the create flags live in `sks-pr` and
  `references/github.md`. Run the `sks-pr` duplicate/stack check
  first: no new PR if an open one already delivers the change; stack on
  that PR's branch when your change depends on it.
- **Run `sks-review` before requesting merge** — it applies the
  YAGNI lens and flags over-engineering. Deliberate corner-cuts in code carry
  a `ponytail:` comment naming the ceiling and upgrade path. Reports only — a
  human approves. When review fixes move the PR head, run the adversarial
  review loop below.
- **Merging is `sks-land`.** Stack waterfalls, the admin-merge doctrine
  per org, the watch-is-not-merge rule, and the conflict recheck between
  links all live there; this skill ends at "PR open, reviewed, green".
- **Direct push to `main`:** ONLY when the user explicitly says "push to
  main" / "land it".

## Adversarial review loop

A review pass on a PR head that ends in fix commits pushed to that
branch moves the head and stales the review. Run the loop until a
full pass comes up empty:

1. Open a disposable git worktree at each new head, never the main
   checkout.
2. Re-verify every prior finding at the new head: read the file, run the
   guard spec. Then probe the fix commits adversarially. Mutation-test the
   regression guard: drop the fix line, confirm the new test fails, restore
   it. Trace every caller of a changed signature. Grep the tree for
   identifiers a rename was meant to eliminate. Check serialized key
   contracts consumed outside the repo, such as charts, manifests, and
   templates.
3. Fix a new blocking or important finding as a child commit in the same
   worktree, never a rewrite. The flag test applies: the finding is
   introduced by the change, discrete, and has a demonstrable call path.
   Push to the same branch and verify the PR head moved (the head read
   is in `references/github.md`).
4. Repeat until a pass over the final head yields no new blocking or
   important finding. Post one head-pinned review per head per `sks-review`
   `references/re-review-head-movement.md`. Mark files viewed.
5. "Nothing came up" is proven by the last empty pass, not by stopping
   early.

## Drafting GitHub messages (family invariants)

English across the family; `#N` for standalone refs; commit↔PR parity.
Exact shapes live in the owning skills:

| Surface    | Owner            | Shape                              |
| ---------- | ---------------- | ---------------------------------- |
| Commit     | `sks-commit`     | plain title, org trailer, sign-off |
| Issue      | `sks-issue`      | problem statement + `- [ ]` ledger |
| Discussion | `sks-discussion` | context + open question            |
| Comment    | `sks-comment`    | one finding per comment            |
| PR         | `sks-pr`         | title = commit subject             |

Prose mechanics (no-wrap, `@` escaping, full URLs, evidence style,
template detection) are owned by `sks-edit` — load it when drafting any
of the above. NEVER pass bodies inline on the command line — shell
expansion mangles backticks/`$`; write to a file, pass the file, then
re-read the stored body (the flags are in `references/github.md`).

## Authoring-skill identification (write phase)

When the unit writes code or docs, load `sks-edit` — the umbrella under
`skills/software-development/` — and use its match table to apply the matched
topic file's rules (`sks-edit` `references/ts.md`, `nix.md`,
`text.md`, …) with its no-double-apply rules. Shared write conventions (comment
policy, prose caps) live in
`skills/software-development/sks-edit/references/text.md`.

## Test-first and pre-PR verification

A behavior change starts test-first: write or extend a test that
fails for the intended reason — RED means the test actually ran and
failed for the intended gap, not a broken setup — then the minimal
change to GREEN, then refactor while green. A test that was only
written does not count, and production code is not touched until RED
is confirmed.

Before the PR opens, run the repo's own pinned checks (build, types,
lint, tests) over the affected scope and record each exit status. A
blocked or failed required check is NOT READY; a check that could not
run is reported NOT RUN — never PASS, never zero matches. Tests run
only against local or dedicated test resources. Evidence shapes and
the report contract: `references/verification-gate.md` — read it
before opening the PR or declaring the unit done.

## Done is proven, not asserted

"`pushed` / `landed` / `merged`" are claims until verified against real
output:

- Verify landing: read the PR's state, URL and head after create/merge
  (the read-back is in `references/github.md`); the push command's
  own success lines prove nothing.
- Re-measure any number (commits, PRs, files) before stating it; label
  unverified figures as such.
- Surface blocked steps (branch protection, a wrong-account refusal, a
  rejected push) with recovery — never silently skip.
- **Compare shas at one fixed width.** The recipes are in
  `sks-commit` `references/git-recovery.md`.
- **Size the PR from a stat, never from the push output** — `git diff
  --stat origin/main..HEAD` is the number that goes in the PR body.
- **Prove cross-branch parity diff against diff** — recipe in
  `sks-commit` `references/git-recovery.md`; a failed parity check is not a
  passed one.
- **Post-landing coherence check:** the unit leaves the codebase with
  the same or fewer dominant paradigms than it found; a genuinely new
  domain carries the ADR-style justification note in its description.
  Recoherence work is finished, never parked mid-transition.
- **Completion is machine-verifiable, never self-reported:** the
  checks ran and passed. Heuristic signals (e.g. "skip tests for
  now", "pre-existing bug") warn but never block; a gate blocks only
  on conditions the worker can still fix — an unfixable condition is
  reported as blocked with its recovery, never retried in a loop.
- Report execution state in exact words — inspected, changed
  locally, verified locally, committed, pushed, blocked — and never
  claim "fixed" until the proving command has been rerun. When the
  same failure signature keeps recurring, stop broad retries and
  narrow the scope.

## Repo class detection

| Signal                                     | Implication                                                      |
| ------------------------------------------ | ---------------------------------------------------------------- |
| `AGENTS.md` with `Related:` URL            | follow it                                                        |
| `doc:` prefix convention                   | doc repo → `doc:` titles                                         |
| branch protection on `main`                | PR mandatory                                                     |
| git repo (`.git/`)                         | `git push -u origin <branch>` sets tracking on first push     |
| NixOS/infra (org examples: `references/shikanime.md`) | `nix eval`/`nix build` before switch; control-plane needs quorum |

## Keep AGENTS.md current

Append a SHORT note (1–2 lines) when a change/convention/quirk would alter
future agent behavior: enforced hooks, branch protection, push policy,
mid-task quirks. Skip per-task detail.

## Pitfalls

Pitfall index, loaded on demand:

Deep recipes live in `references/`; read the file when its condition fires:

- `references/producer-removal.md` — a unit deletes a seed, upsert, hook,
  or column: consumer enumeration and the skipped-step tell.
- `references/branch-protection.md` — probing whether `main` is protected,
  or a push/merge is rejected: ruleset-based detection (the classic read
  404s), the code-owner-review rule forcing the admin squash merge, gitlint
  CC1 sign-off.
- `sks-commit` `references/git-recovery.md` — a git op errors, sha-width compare:
  stray commit on protected `main`, foreign WIP commit, rebase onto moved
  `main`, silent push no-op, diverged branch, lost worktree, mine-a-revert
  backport, re-applying a stale PR diff (reverts newer main as a rider),
  pathless `restore` wiping the whole tree, discarding an unpushed
  commit, cross-branch parity check, a fix that must stay a child commit
  of a pushed head, headless squash of a conflicted commit.
- `references/git-commit-pitfalls.md` — any git-based repo
  (`manifests`): commit envelope (gitlint CC1), DU conflicts, autosquash
  duplicate subjects, polluted PRs, parallel agents on a shared checkout,
  staging only your hunks.
- `references/github.md` — a `gh` flag errors or a PR verifies wrong,
  web-diff padding, the commits-list lag after create: missing flags on
  create and on head reads, head-branch immutability, credential-helper
  account split, inline review comment payloads.
- `references/cloud-pi-native.md` — working in either cloud-pi-native
  repo: `cloud-pi-native-core` (Alchemy v2 library: commit envelope,
  gates, Renovate shape) or the `cloud-pi-native/console` repository
  (French artifacts, checkout layout, toolchain commands,
  unsalted-token/ArgoCD/GitLab-409 pitfalls, migration parity, preview
  deploys on `labeled` only, reading the reference checkout read-only).
- `sks-harness` `references/cdp-attach.md` — driving a GitHub page through the Chrome
  debug port for UI-only recipes (Origin-suppressed WS attach).
- `references/pitfalls.md` — dual-clone discipline (skill mirror vs the
  org repo root), dirty working copies, kustomize generator-not-found,
  two `patches:` blocks, alias-in-prose, body wrapping.
- `sks-edit` `references/sops-secrets.md` — decrypt-editing
  sops files for Flux: recipient set,
  unwrapped binary, INI store traps, extension-driven format, live-config
  seeding.
- `references/route-audit.md` — auditing Gateway routes: hostname dupes,
  nishir/nishir-tailnet split, forbidden annotations, reading the live
  Envoy route table from the gateway admin config dump.
- `references/inference-router.md` — the nishir inference topology:
  gufo, the llama-cpp embedding StatefulSet, route keys, and
  the preset ConfigMap.
- `references/inference-gateway-probe.md` — probing the mTLS inference
  gateway (a bare probe returns 000 by design).
- `references/nix-flake-quirks.md` — machines-class flakes: devenv shells,
  `${{ }}` escaping, per-host eval, SOPS_AGE_KEY env.
- `references/nixos-kernel-config-pitfalls.md` — RPi kernel options, comin
  vs sync2 deploy paths, slow aarch64 remote builds.
- `references/infrastructure-gateway-migration.md` — migrating
  `kind: Ingress` to Envoy Gateway / Gateway API.
- `references/structural-audit.md` — repo-wide structural audits:
  dangling-file scan classes, live-vs-manifest cross-checks.
- `references/image-digest-pinning.md` — pinning images on the mixed-arch
  fleet; post-merge CrashLoopBackOff pod cycling.
- `references/project-rename-sweep.md` — renaming a repo-internal project
  end to end (module path, CLI binary, flake outputs, docs).
- `references/css-quote-loop.md` — treefmt vs eslint style wars in
  dual-formatter repos (quotes, key order, hex case, degradations).
- `references/pnpm-monorepo.md` — pnpm/TS monorepos (websites, fade):
  worktree devenv, per-package tsc, import rewrites, ghstack poisoning.
- `references/orphaned-record-drift.md` — live records drifting from
  manifests (orphaned CRs, stale state).

## Verification

```bash
git status && git branch --show-current
```

Then verify the card matches reality per `sks-task` — never completed on the
worker's own say-so.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `docs/agent-workflow.md` — the standard workflow map and coordination
  ladder this loop plugs into.
- `sks-plan` / `sks-iterate` — the plan plane and the loop that hands this
  skill its units.
- `sks-issue` / `sks-pr` — the issue and PR sides. `sks-commit` — the
  commit envelope.
- `sks-delegate` — isolation. `sks-task` — stacked PRs. `sks-swarm` —
  agent cluster.
- `sks-review` — phase 5. `sks-pr-ready` — draft to ready before landing.
- `sks-tldr` — the end-of-loop block closes the loop.

## Cleanup

Resources the dev loop creates; remove when a unit lands or
is abandoned.

### Isolation worktree

Units run in a fresh worktree (`sks-delegate` dirs). Reclaim the
directory and the branch together via `sks-gc`; verify with
`git worktree list`.

### Scratch copies

Manual `/tmp/wip*` copies are untracked scratch. Remove only your own:
list, confirm ownership from content, then delete. Never sweep another
session's scratch by glob.
