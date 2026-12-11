---
name: sks-context
description:
  "Use when working in a target org's repos or operating the agent harness
  (Hermes or Mistral Vibe, AutoClaw, dsh): the ecosystem map, environment
  facts, and harness references."
version: 0.3.1
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - environment
      - conventions
      - catalog
      - harness
    related_skills:
      - sks-dev
      - sks-delegate
      - sks-commit
      - sks-land
      - sks-pr
      - sks-selfupdate
platforms:
  - linux
  - macos
  - windows
---

# Skills Context

The shared context for the workflow skill family: one doctrine, the
environment assumptions every skill builds on, how the family fits
together, and the harness surfaces behind
`references/`. Every sibling skill assumes this model; read it before
working in any target-org repo, and when sibling skills seem to conflict
with each other.

## When to Use

- Starting work in any target-org repo, before picking a workflow skill.
- Unsure which sibling skill owns a concern — the family table routes it.
- Sibling skills appear to conflict — this doctrine arbitrates.
- The user asks anything about the harness in use, even by indirect name
  ("this tool", "you") — how it is configured, where a setting or file
  lives, or why the agent did or did not act.
- A task needs this catalog installed into the harness, or the harness's
  operation explained — the matching reference below carries the detail.

## One doctrine

The lifecycle is **discussion → issue → issue comments → PR**:

- The issue body is the problem statement; acceptance criteria are a
  command-decidable tasklist — the gate ledger.
- Issue comments carry findings and evidence; the PR proves the ledger
  N-of-N.
- The PR↔issue link is Development metadata added at triage, never a body
  line.
- Landing is `gh pr merge --squash` for a lone PR; a native stack lands
  top-first with `gh stack merge` (`sks-land`). A direct push to `main`
  needs explicit user authorization.

The working stance behind every unit: prefer the long-term solution, fix the
root cause, never land a tactical patch that accrues debt. There is no hard
SLA — correctness and durability outrank turnaround time, so take the time to
do it properly.

Coherence is the standing constraint behind that stance, decoherence
its failure mode: a system decoheres as locally-valid but mutually
incompatible models accrete,
until the cost of change is dominated by translating among them. Two
forces drive it — change rate and un-finished transitions — so a unit
that re-models what an owning skill already models is refused here and
routed to its owner; an overlapping skill is folded into its owner or
split to file-disjoint siblings, never shipped as a parallel dialect.

Skill bodies are org-neutral; org-specific conventions load on demand from
per-skill `references/<org>.md` files. Read `references/shikanime.md` for
the shikanime org: identity, checkout layout, remote split, protected
repos, commit trailers, toolchain.

## Board substrate

The board is the live execution state of the workflow — not an optional
add-on. The three surfaces keep distinct roles:

- The **issue** is the external contract: problem statement plus
  command-decidable acceptance criteria.
- The **board card** is the live execution state: cards move
  `ready → running → done/blocked`; the dispatcher claims ready cards and
  spawns the assigned profile in an isolated workspace.
- The **PR** is the artifact; the card's metadata carries the evidence
  (changed files, findings, verification output).

A card is created when a unit becomes executable — by `sks-plan` when a
unit is scheduled, by `sks-iterate` when work is picked up — wired to its
dependencies and closed only on verified evidence with the harness board
primitives; `references/harness.md` routes the board surface to the
mapping file of the harness in use. One card per unit of work: the card
references the issue, it never restates it — no duplicate ledgers.

Delegation vs cards: delegated children are in-process — same session,
results return to the parent directly, and the fan-out dies with the
session. Cards are out-of-process — the dispatcher spawns the assignee in
an isolated workspace, state survives restarts, and joins are scheduled
by auto-promotion instead of by a waiting parent. Delegate when the unit
fits inside the current work and the parent will verify and fold in the
result itself; card it when the unit must outlive the session, needs an
audit trail, belongs to a different profile, or the join must survive the
parent crashing. The two compose: a delegated parent may mirror its tree
to cards (see `sks-async`).

A child self-report is never proof: verify the artifact before the card
moves to done. When the harness has no board, degrade gracefully to the
existing issue/execution ledger — the doctrine holds, the board is simply
implicit.

## Coherence gate

Before any new skill, module or doc, run this gate:

1. What existing model owns this concern? None owns it: proceed.
2. An owner exists: count the translation surface the proposal adds;
   a new dialect of an owned model is refused even on explicit human
   request — state the refusal, offer the fold (extend the owner) or
   the split (file-disjoint sibling), and log it in the issue.
3. Sweet Spot bound: tolerate at most a few dominant paradigms plus
   jitter; a proposal adding a paradigm past that bound needs an
   ADR-style justification in the unit itself.

## Environment assumptions

Every family skill assumes, without restating:

- Work runs as an agent account with org membership. Probe before work:
  `gh api user --jq .login` and
  `gh api repos/<org>/<repo> --jq '{push: .permissions.push, triage: .permissions.triage}'`.
  `triage: false` rejects every issue-metadata write class (each with a
  different misleading error) — delegate the writes to the identity with
  rights (`shikanime` on cpn) and report a blocked sweep, never a
  field-by-field retry; `sks-triage` → `references/write-permissions.md`
  is the canonical home for the probe and its false case.
- Org-wide sweeps skip archived and empty repos. Enumerate with
  `gh repo list <org> --json name,isArchived,defaultBranchRef`, and intersect
  `search/issues?q=org:` counts with that filtered set — the search API has
  no archived filter and counts archived repos.
- Trunk is `main@origin` and may be protected by rulesets — the classic
  branch-protection endpoint reads ruleset-backed repos as unprotected.
- Every implementation unit runs in a fresh jj workspace pinned to
  `main@origin`; the cloned checkout is a read-only reference surface.
- A push that must run as a given `gh` account goes through
  `scripts/push.py`: one commit as a branch, pushed without force, the
  remote head read back, and the starting account restored on every exit
  path. `sks-pr` owns the pull request step around it.
- Commits carry a plain-English imperative title, the org co-author
  trailer, and any repo-mandated sign-off; `sks-commit` owns the shape.
- Claims — pushed, landed, merged — are proven against real command output
  before reporting; success lines prove nothing.
- Unmet assumptions surface as `BLOCKED: <req> — <evidence> — <recovery>`,
  never as a silent scope change.
- The account's hourly GraphQL budget is shared with the fleet's cron jobs, so
  `gh` writes can fail mid-flow while plain REST keeps working: read
  `references/gh-api-budget.md` when any `gh` call reports a rate limit.

## Harness surfaces

Skill bodies stay harness-neutral. The generic primitive interface —
the six surfaces every harness maps — lives in `references/harness.md`;
read it whenever a body names a primitive (skill surface, ledger, board,
delegation, scheduler, operator surface). Each harness's concrete
mapping loads on demand:

- When running under the Hermes harness, read `references/hermes.md` for
  the execution-ledger toolset, the board primitives, and the media and
  screen surface.
- When running under Mistral Vibe, read `references/vibe.md` for skill
  discovery, the config and env surface, Desktop-vs-CLI differences,
  plugins, and this catalog's resync routes.
- When running under AutoClaw, read `references/autoclaw.md` for the
  skills directory, the goals ledger, the team sessions board, the job
  scheduler, and the config file surface.
- When running under dsh (the DeepSeek harness), read
  `references/dsh.md` for the profiles and sessions layout, the ledger
  toolset, and the plugin surface.

The mapping table in `references/harness.md` routes each primitive to
its mapping file. Catalog resync on the Hermes side is `sks-selfupdate`;
the Vibe-side routes live in `references/vibe.md`.

## How the family fits

| Concern                    | Skill                                             |
| -------------------------- | ------------------------------------------------- |
| Pre-issue convergence      | `sks-discussion`                                  |
| Issues and the gate ledger | `sks-issue`, `sks-issue-refine`, `sks-triage` |
| Isolation for every unit   | `sks-delegate`                                    |
| Commits                    | `sks-commit`                                      |
| Review                     | `sks-review`                                     |
| PRs                        | `sks-pr`, `sks-pr-ready`, `sks-triage`         |
| Landing                    | `sks-land`                                        |
| Fan-out and swarm          | `sks-async`, `sks-swarm`                          |
| Board state                | `sks-project`                                     |
| Live execution state       | harness board primitives (see "Board substrate") |
| End-of-loop block          | `sks-tldr`                                        |

The coordination ladder is one-way and takes the minimum rung that fits:
`sks-delegate` — one unit; `sks-async` — N parallel units, one repo;
`sks-swarm` — units needing different machines or capabilities.

## Procedure

1. Read the org reference for the org in play — for shikanime repos,
   `references/shikanime.md`; for cloud-pi-native repos,
   `references/cloud-pi-native.md`. When running under a harness, also
   read its mapping file — `references/hermes.md`, `references/vibe.md`,
   `references/autoclaw.md`, or `references/dsh.md` — routed by
   `references/harness.md`.
2. Run the assumption probes above before any unit; report unmet ones as
   blockers.
3. Route the work through the family table; when a sibling skill's
   instructions contradict this doctrine, the doctrine wins and the
   conflict is filed as an upstream issue.

## Pitfalls

- Citing a sibling skill's `references/<org>.md` as an org-neutral fact —
  those files are org-specific by convention.
- Treating an unprobed assumption as true: an expired gh token or missing
  push right invalidates every downstream step, so probe first.
- Inventing org facts the reference file does not carry; probe the live
  repo instead and update the reference with what the probes return.

## Verification

```bash
gh api user --jq .login
gh api repos/<org>/<repo> --jq '{push: .permissions.push, triage: .permissions.triage}'
test -d .jj && jj log -r 'main@origin' -n 1 --no-graph -T 'commit_id.short()'
```

## See also

- `sks-context` — environment and harness facts, tool choice; read it first.
- `docs/agent-workflow.md` — load when the task spans several `sks-*` skills
  or needs the family map and coordination ladder.
- `sks-dev` — the full dev loop this context underpins.
- `sks-delegate` — the isolation entry every unit passes through.
- `sks-commit` / `sks-land` — the commit and landing shapes.
- `sks-selfupdate` — the whole-catalog curate, land, and resync pass.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `references/harness.md` for the primitive interface; the
mapping file of the harness in use carries the ledger toolset.
