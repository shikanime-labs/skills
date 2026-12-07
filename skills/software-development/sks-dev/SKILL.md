---
name: sks-dev
description:
  "Use when running the local dev loop in a target org's repos: branching in a
  fresh jj workspace, push-to-origin, jj bookmark tracking, and landing via
  plain gh pr merge or direct push."
version: 0.11.1
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - jj
      - workflow
    related_skills:
      - sks-review
      - sks-async
      - sks-delegate
      - sks-swarm
      - sks-commit
      - sks-pr
      - sks-land
      - sks-converge
      - sks-context
platforms:
  - linux
  - macos
  - windows
---

# Dev Workflow

End-to-end local dev loop for the target org's repos: branching, pushing to
`origin`, jj bookmark tracking, landing (PR vs direct push). Environment facts
(org identity, repo paths, toolchain, branch protection, push policy, pre-work
probes) live in `sks-context` and its org references — read it when
operating in any target-org repo. Cloud-pi-native console repo facts live in
`references/cloud-pi-native.md` — read it when working in the
cloud-pi-native/console repository. Deep recovery recipes live in
`references/` behind the load conditions in "Pitfall index".

## Plan lookup

Before working an item, read the `sks-plan` that produced it and use its unit
table and dates. The plan owns Start date and Target date; never replace them
with a guess. If no plan exists, say so and route the item back to `sks-plan`
before proceeding.

## When to Use

- "Start working on a repo of the org" — end-to-end dev loop from discussion
  to landing.
- "Push to origin and land this PR" — landing path (branch protection, stack).
- "Recheck a stacked PR before landing it" — re-read every link's live merge
  state; rebase a conflicting link onto the new base.
- "Isolate this one unit in a clean workspace" — `sks-delegate` (concurrent WIP
  must not fold in).
- "Fan out this work into parallel streams" — `sks-async` parallel split.
- "Distribute across a cluster of agents" — `sks-swarm` (A2A routing).
- Assumption validation gate fails — probe and report blockers before work.

## Coordination ladder (stack → async → swarm)

Pick the coordination tool by unit count and infrastructure before branching;
the ladder takes the minimum tool that fits:

| Situation                          | Tool        | Shape                                  |
| ---------------------------------- | ----------- | -------------------------------------- |
| One unit (always, even trivial)    | `sks-delegate` | fresh jj workspace pinned to           |
|                                    |             | `main@origin`, bookmark scoped to it   |
| N parallel units, one repo         | `sks-async` | one workspace per unit; fix shared     |
|                                    |             | contracts before fan-out               |
| Units needing different machines   | `sks-swarm` | A2A routing by capability tag,         |
| or capabilities                    |             | machine, live runner pressure          |

Escalation is one-way: `sks-delegate` → `sks-async` → `sks-swarm`. Never
implement in the cloned checkout; never spin a swarm for one unit; never fan
out before the issue ledger is settled.

Before picking up any unit, read the Shikanime Studio board
(`sks-project`) and take the next card from the rightmost active column —
the board is the tactical plan; this ladder only picks the coordination
tool for the unit you already have.

## Lifecycle (ordered phases; gates in **bold**)

| #   | Phase                                        | Owner                | Gate                  |
| --- | -------------------------------------------- | -------------------- | --------------------- |
| 0   | Discussion (RFC) if unconverged              | `sks-discussion`     | entry                 |
| 1   | Issue: create → triage                       | `sks-issue`          | —                     |
| 2   | Refine issue to convergence                  | `sks-issue-refine`   | **ledger settled**    |
| 3   | Branch + implement (fresh jj workspace)      | `sks-delegate`          | **workspace created** |
| 4   | Commit (plain-English + org trailer)         | `sks-commit`         | **commit shape**      |
| 5   | Adversarial code review                      | `sks-review`      | **review gate**       |
| 6   | PR: ensure issue → open → triage             | `sks-pr`    | —                     |
| 7   | Land (`gh pr merge --squash`)                | this / `sks-land`    | **branch protection** |
| 8   | Close issue deliberately (N of N)            | `sks-issue`          | **ledger discharged** |

Never skip triage (ledger unsettled), review, or the draft→ready flip
(`sks-pr-ready`).

The kanban card is the state layer around these phases: the issue stays
the contract, the PR the artifact, card metadata the evidence. At loop
start, claim the unit's card if it came from the board, or create one
(`kanban_create` with the issue reference and `parents` for dependencies)
if the unit became executable without one. Heartbeat long builds
(`kanban_heartbeat`), park with
`kanban_block(kind=dependency|needs_input|capability|transient, reason)`,
and close with `kanban_complete(summary, metadata)` — `changed_files` and
the PR link in metadata — only after the landing is verified; a
self-report is never proof. Durable notes across
worker runs go in `kanban_comment`. When the harness has no kanban,
degrade gracefully to the todo ledger below.

Track the unit in the harness todo toolset (`todo_list`): one entry per
lifecycle phase, marked complete only when the phase's gate has passed and
the phase's work is done, and marked skipped when the phase does not apply
(e.g. phase 0 on an already-converged discussion) — the todo list is the
execution record; status prose only reports outcomes.

## Removing a producer: enumerate its consumers first

A deletion that is correct at the source (a seed, an upsert, a hook, a
column) is not correct until every consumer of the removed data is checked.
Test the "now-empty" case explicitly: when the removed producer was the
**only** source, its consumer renders nothing, and a green unit suite will
not say so — the suites assert the source, not the view.

1. Before deleting, grep the repo for every read of the data (`<field>`,
   `<table>`, `<event>`), including the client and any reconciler loop.
2. Classify each consumer: still fed by another source → leave it;
   now starved → it needs its own change in the same unit.
3. When a UI element loses its data source, do **not** delete the element to
   make the symptom disappear — check what it displayed before the
   producer existed (`jj file show -r '<introducing-commit>-' <file>`,
   `git log -S'<expression>'`). The historical implementation is the
   precedent: restoring it beats inventing a new model, and it already
   handles the look the user expects.
4. Re-add the one guard history did not need: rows written by the old
   producer persist in existing records, so the consumer must still filter
   them or it will render the entity twice.

The tell that this step was skipped is a user report of an empty or
missing element after a "clean" removal — treat it as a consumer you did
not enumerate, not as a UI bug to patch over.

## Pre-existing defects found mid-unit

Implementation sometimes reveals a defect that predates the unit (broken
anchor, dead reference, wrong command). The unit never absorbs it silently
and never works around it:

1. File an upstream issue (`sks-issue`) with the evidence.
2. Fix it as its own stacked link (`sks-delegate` → `sks-pr`) — same stack
   as the current unit when the unit depends on it, otherwise the next link
   off `main`; never a hidden hunk inside the current PR's diff.
3. Do not leave it behind: an issue recorded without the stacked fix is an
   open loop, not a disposition.

A correction to a pushed PR is a **child commit**, never a rewrite — the
pushed head already carries green checks and a review request. Same PR,
same bookmark, fast-forward push (`jj bookmark move <b> --to @` → `jj git
push --bookmark <b>`). Restoring a wrongly-deleted hunk in that child is
`jj restore --from <base> --to @ <file>`; name the file — a bare `.` resets
the whole tree (`references/jj-recovery.md`).

## Core rule: push to the org repo

Push working branches to `origin` — the cloned org repo. The gh remote is
canonical even when the local path says otherwise (the org remote split).
Operate at the org's standard repo checkout root (org path layout per
`sks-context`, org references).

**Agent mode:** agent gh account holds org membership, pushes to `origin`,
opens PRs `--head <org>:<branch>`, commits carry the org co-author trailer
(org value in `sks-context`'s org references; `sks-commit`).

## Workspace (every unit) + post-push verification

Every implementation unit runs in a fresh `jj` workspace pinned to
`main@origin` (`sks-delegate` owns the recipe; the cloned checkout is never the
working surface). After push, verify from the isolation workspace — it is a
jj repo with no `.git`, so use jj-native commands and pass `-R` to gh:

```bash
jj diff -r 'main@origin..@' --git --stat   # intended scope only
jj bookmark list                           # bookmark == @
gh pr view <n> -R <org>/<repo> --json headRefOid   # must equal @
```

## Validate assumptions before work — report unmet as blockers

Probe and RECORD each; an unmet requirement is a reported blocker, never a
silent scope change:

- `sks-context` owns the gh identity and push-right probes, with the org
  quirks behind them
- jj repo: `.jj/` / `jj status` → `jj bookmark track` before push
- issue exists and is triaged (issue-first) — else `sks-issue` then
  `sks-issue-triage`; an untriaged issue routes there before implementation
- NixOS repo: `nix` available (build-verify gate)

Report unmet requirements as `BLOCKED: <req> — <evidence> — <recovery>`,
and park the unit's card with `kanban_block` naming the `kind`.
Independent unblocked streams may fan out (`sks-async`) while the blocker is
surfaced.

## Branch discipline

- Branch off `main`: `fix/<slug>`, `feat/...`. Some repos protect `main`
  (org examples: `sks-context`) — never commit there; land via
  PR.
- **Detect protection via RULESETS, not classic branch protection** — the
  classic endpoint 404s on ruleset-backed repos and misleadingly reads as
  "not protected"; the `require_code_owner_review` rule is what forces
  `--squash --admin`, and gitlint CC1 rejects commits without
  `Signed-off-by`. Full probe commands and org examples:
  `references/branch-protection.md` — read it when probing protection or a
  push/merge is rejected.

## Rebuilding a branch whose bookmark is immutable

A pushed bookmark is immutable — `jj rebase -d main -r <branch>` fails with
"Commit ... is immutable". Rebuild on a fresh trunk commit with
`jj restore --from` (ONLY the intended files — unrelated edits to the same
file ride along, so diff against `main` before pushing), then
`jj bookmark set --allow-backwards` and push (lease semantics). Full
recipe: `references/jj-recovery.md` ("Rebuilding a branch whose bookmark is
immutable").

## Push flow

```bash
jj git remote add origin "git@github.com:<org>/<repo>.git" 2>/dev/null || true
jj bookmark create <branch> -r @        # brand-new branch FIRST, then track
jj bookmark track <branch> --remote=origin
jj git push --remote origin -b <branch>
```

jj does not auto-track bookmarks — without `track`, push is rejected. Never
trust a success line: a rewrite can leave the bookmark behind and `git push`
then reports "Everything up-to-date" while pushing nothing. Verify the
bookmark and PR head actually moved (`jj bookmark list`; `gh pr view <n> -R
<org>/<repo> --json headRefOid` vs local `jj log -r @ -T
'commit_id.short()'`). Recovery: `references/jj-recovery.md`.

An **unpushed** child that went wrong (`jj abandon @`) is the cheapest
undo — it leaves the parent and bookmark untouched and `@` becomes a fresh
empty child. Prefer it over `restore` when the whole change is wrong;
reserve `restore --from <rev> --to @ <file>` for partial undo, and always
name the file.

Narrowing an already-pushed PR in place (drop a file/hunk, no new PR):

```bash
jj restore --from @- --to @ <file-to-drop>
jj diff -s                                  # ONLY intended files remain
jj describe -m "<same subject>"             # re-signs + re-points bookmark
jj git push --remote origin -b <branch>     # "move sideways" — no force
```

After a multi-line block deletion, re-read the file: a trailing comment
anchor can get duplicated — remove the stray copy before pushing.

## Landing

- **PR (default):** `sks-pr` → push `origin`, create PR
  `--head <org>:<branch>` (`<org>` is the repo OWNER, not the gh login), base
  `main`. Run the `sks-pr` duplicate/stack check first: no new PR if an open
  one already delivers the change; stack on that PR's branch when your change
  depends on it. Inside a jj isolation workspace gh has no git remote — pass
  `-R <org>/<repo>` explicitly.
- **Run `sks-review` before requesting merge** — it applies the
  YAGNI lens and flags over-engineering. Deliberate corner-cuts in code carry
  a `ponytail:` comment naming the ceiling and upgrade path. Reports only — a
  human approves.
- **Merging is `sks-land`.** Stack waterfalls, the `--admin` merge doctrine
  per org, the watch-is-not-merge rule, and the conflict recheck between
  links all live there; this skill ends at "PR open, reviewed, green".
- **Direct push to `main`:** ONLY when the user explicitly says "push to
  main" / "land it".

## Drafting GitHub messages (family invariants)

English across the family; `#N` for standalone refs; commit↔PR parity.
Exact shapes live in the owning skills:

| Surface    | Owner          | Shape                                                |
| ---------- | -------------- | ---------------------------------------------------- |
| Commit     | `sks-commit`   | plain capitalized title, labeled body, org co-author trailer + repo-mandated `Signed-off-by` |
| Issue      | `sks-issue`    | stable problem statement + `- [ ]` ledger           |
| Discussion | `sks-discussion` | RFC: context + open question; no acceptance criteria |
| Comment    | `sks-comment`  | findings/proofs, cited evidence, one finding per comment; directed-value bar and look-back owned there |
| PR         | `sks-pr`       | title = commit subject; body = queried repo/org template or fallback shape (`sks-edit` references/github-text.md); issue link = Development metadata |

Prose mechanics (no-wrap, `@` escaping, full URLs, evidence style, template
detection) are owned by ``sks-edit` SKILL.md —
load it when drafting any of the above. A ledger item is
command-decidable and done only once its
check ran; close the linked issue deliberately after N-of-N verified.
NEVER pass bodies inline via `--body "..."` — shell expansion mangles
backticks/`$`. Write to a file, pass `--body-file`, then re-read the stored
body.

## Authoring-skill identification (write phase)

When the unit writes code or docs, load `sks-edit` — the umbrella under
`skills/software-development/` — and use its match table to pick the
`sks-edit-<subject>` skill for the files being edited; apply that skill's
rules and its no-double-apply rules. Shared write conventions (comment
policy, prose caps) live in
`skills/software-development/sks-edit/references/text.md`.

## Done is proven, not asserted

"`pushed` / `landed` / `merged`" are claims until verified against real
output:

- Verify landing: `gh pr view <n> --json state,url,headRefOid` after
  create/merge; the push command's own success lines prove nothing.
- Re-measure any number (commits, PRs, files) before stating it; label
  unverified figures as such.
- GitHub's web diff pads file context — never size a PR from it. Re-measure
  with `gh pr view <n> --json files` / `jj diff -r <branch> --git --stat`.
  Narrow title + large stat = scope-creep check against `main@origin`.
- Surface blocked steps (branch protection, 403 wrong account, jj tracking
  conflict) with recovery — never silently skip.
- **Quote jj `-T` templates.** `jj log -r @ -T 'commit_id.short()'` — an
  unquoted `()` is a bash syntax error, not a jj one, and the wrapper gets
  blamed for it. Same for any `$(…)` whose inner command carries a quoted
  revset: write the command to a script file instead of nesting quotes.
- **Compare shas at one fixed width.** A parentage guard that cuts a remote
  sha to 9 chars and compares it against a 12-char local one fires on every
  branch; `${PARENT:0:9}` both sides, then assert.
- **A commits endpoint that 422s with `files: null` right after a push is
  read-after-write lag**, not a bad push — the compare endpoint is
  consistent: `gh api "repos/<org>/<repo>/compare/<base>...<head>" --jq
  '.files[].filename'`.
- **Size the PR from a stat, never from the push output** — `jj diff -r
  'main@origin..@' --git --stat` is the number that goes in the PR body.
- **Prove cross-branch parity with `--from/--to`, not `-r`.** The same fix
  ported to two branches is done when the net diff against each base is
  byte-identical: `jj diff --from <base>@origin --to <head> --git <file>`
  for each side, then `diff` the two outputs. `-r` and `--from` are
  mutually exclusive — `jj diff -r <rev> --from <base>` is a usage error,
  and a failed parity check is not a passed one. Re-measure the net diff
  after every child commit: a fix pushed on top of a wrong earlier commit
  shows the *sum*, not the intended change, in the PR's file view.
- **Post-landing coherence check:** the unit leaves the codebase with
  the same or fewer dominant paradigms than it found; when it cannot
  (a genuinely new domain), the unit carries the ADR-style
  justification note in its description. Recoherence work is
  finished, never parked mid-transition — parking converts one
  transition into two.

## Repo class detection

| Signal                                     | Implication                                                      |
| ------------------------------------------ | ---------------------------------------------------------------- |
| `AGENTS.md` with `Related:` URL            | follow it                                                        |
| `doc:` prefix convention                   | doc repo → `doc:` titles                                         |
| branch protection on `main`                | PR mandatory                                                     |
| jj repo (`.jj/`)                           | `jj bookmark track <branch> --remote=origin` before push         |
| NixOS/infra (org examples: read             | `nix eval`/`nix build` before switch; control-plane needs quorum |
| `references/shikanime.md`)                  |                                                                  |

## Keep AGENTS.md current

Append a SHORT note (1–2 lines) when a change/convention/quirk would alter
future agent behavior: enforced hooks (gitlint/commitlint/DCO), branch
protection, push-to-origin policy, mid-task quirks (e.g. broken `#N`
shorthand → use full URL). Skip per-task detail.

## Pitfall index (load on demand)

Deep recipes live in `references/`; read the file when its condition fires:

- `references/branch-protection.md` — probing whether `main` is protected,
  or a push/merge is rejected: ruleset-based detection (classic endpoint
  404s), `require_code_owner_review` forcing `--squash --admin`, gitlint
  CC1 sign-off.
- `references/jj-recovery.md` — a jj op errors: immutable bookmark, silent
  push no-op, `describe -F`/`checkout`/`add` absent, divergent change, lost
  workspace, rebase onto moved `main`, stale working-copy clobber,
  mine-a-revert backport, re-applying a stale PR diff (reverts newer
  main as a rider), pathless `restore` wiping the whole tree, discarding an
  unpushed child, cross-branch parity check.
- `references/git-commit-pitfalls.md` — any git-based repo
  (`manifests`): commit envelope (gitlint CC1), DU conflicts, autosquash
  duplicate subjects, polluted PRs, parallel agents on a shared checkout,
  staging only your hunks.
- `references/gh-cli-gaps.md` — a `gh` flag errors or a PR verifies wrong:
  no `--json` on create, no `--head-ref`, head-branch immutability,
  credential-helper account split, `-R` inside jj workspaces, inline review
  comment payloads.
- `references/cloud-pi-native.md` — working in
  `shikanime-labs/cloud-pi-native-core` (Alchemy v2 library; NOT the
  cloud-pi-native/console repo): commit envelope, gates, Renovate shape.
- `references/pitfalls.md` — dual-clone discipline (skill mirror vs the
  org repo root), dirty working copies, kustomize generator-not-found,
  two `patches:` blocks, alias-in-prose, body wrapping.
- `sks-edit` `references/sops-secrets.md` — decrypt-editing
  sops files for Flux: recipient set,
  unwrapped binary, INI store traps, extension-driven format, live-config
  seeding.
- `references/route-audit.md` — auditing Gateway routes: hostname dupes,
  nishir/nishir-tailnet split, forbidden annotations.
- `references/lws-router-mode.md` — llama.cpp router mode, LWS capacity on
  the Halo nodes, or the inference gateway plane (Backend /
  AIServiceBackend / preset ConfigMap).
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
- `references/cloud-pi-native.md` — working in the
  cloud-pi-native/console repository: French artifacts, checkout path and
  layout, toolchain commands, unsalted-token/ArgoCD/GitLab-409 pitfalls,
  migration parity, jj/git snapshot desync, preview deploys on `labeled`
  only, reading the reference checkout without `update-stale`.

## Verification

```bash
jj status && jj log -r @ -T 'bookmarks ++ " "'
```

Then verify the card matches reality: `kanban_show` reports the card
`done` with the summary and metadata (`changed_files`, PR link) the unit
actually produced — never completed on the worker's own say-so.

## See also

`kanban_*` harness primitives — the live execution state around this
loop (create/claim, heartbeat, complete/block); `sks-context` carries the
board doctrine. `sks-issue` / `sks-pr` (issue & PR sides), `sks-commit`,
`sks-delegate` (isolation), `sks-async` (stacked PRs), `sks-swarm` (agent
cluster), `sks-review` (phase 5), `sks-pr-ready` (draft→ready flip
before landing), `sks-report` (end-of-loop block closes the loop).
Authoring conventions apply during the write phase via the
`skills/software-development/` authoring skills (identification per family,
rules in each SKILL.md).

## Cleanup

Resources the dev loop creates, and their removal. Run when a
unit lands or is abandoned.

### Isolation workspace

Implementation units run in a fresh workspace
(`../<repo>.fix`, or per-unit dirs via `sks-delegate`).
`jj workspace forget <name>` removes the registration only —
the directory stays. Remove both:

```bash
jj workspace forget <name>
rm -rf ../<repo>.fix
```

Verify with `jj workspace list`.

### Scratch copies

Manual `/tmp/wip*` copies exist outside jj tracking. They are
removed by hand only when they are yours: list first, confirm
ownership from content, then delete. Never sweep another
session's scratch by glob.
