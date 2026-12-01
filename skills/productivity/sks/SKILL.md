---
name: sks
description:
  "Use when entering any sks-* task: route a bare /sks request, an unclear
  skill choice, or a multi-family task to the one skill that owns it, and
  probe the org environment before work."
version: 0.2.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - routing
      - environment
      - conventions
      - catalog
    related_skills:
      - sks-dev
      - sks-iterate
      - sks-edit
      - sks-audit
      - sks-delegate
      - sks-commit
      - sks-land
      - sks-tldr
platforms:
  - linux
  - macos
  - windows
---

# Skills Router

The entrypoint to the `sks-*` catalog: route a task to the one skill that
owns it, then load that skill and stop reading here. It also carries the
doctrine and environment assumptions every sibling builds on; read it before
working in any target-org repo, and when sibling skills seem to conflict.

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

Skill bodies are org-neutral; org-specific conventions load on demand from
per-skill `references/<org>.md` files. Read `references/shikanime.md` for
the shikanime org: identity, checkout layout, remote split, protected
repos, commit trailers, toolchain.

## Environment assumptions

Every family skill assumes, without restating:

- Work runs as an agent account with org membership. Probe before work:
  `gh api user --jq .login` and
  `gh api repos/<org>/<repo> --jq .permissions.push`.
- Org-wide sweeps skip archived and empty repos. Enumerate with
  `gh repo list <org> --json name,isArchived,defaultBranchRef`, and intersect
  `search/issues?q=org:` counts with that filtered set — the search API has
  no archived filter and counts archived repos.
- Trunk is `main@origin` and may be protected by rulesets — the classic
  branch-protection endpoint reads ruleset-backed repos as unprotected.
- Every implementation unit runs in a fresh jj workspace pinned to
  `main@origin`; the cloned checkout is a read-only reference surface.
- Commits carry a plain-English imperative title, the org co-author
  trailer, and any repo-mandated sign-off; `sks-commit` owns the shape.
- Claims — pushed, landed, merged — are proven against real command output
  before reporting; success lines prove nothing.
- Unmet assumptions surface as `BLOCKED: <req> — <evidence> — <recovery>`,
  never as a silent scope change.
- The account's hourly GraphQL budget is shared with the fleet's cron jobs, so
  `gh` writes can fail mid-flow while plain REST keeps working: read
  `references/gh-api-budget.md` when any `gh` call reports a rate limit.

## When to Use

- A bare `/sks` request, or a task whose phrasing names no skill.
- Two or more skill descriptions match and the choice is unclear.
- A task spans several families and needs an order of skills.
- Sibling skills appear to conflict — the doctrine above arbitrates.

When exactly one skill's trigger obviously matches, load that skill directly;
this router is the lazy path for when it does not.

## Route the task

Match the task to the first row that fits, then load the named skill. An
umbrella skill owns its own member table; never read the members from here.

| Task | Skill | Owns |
| --- | --- | --- |
| A defect, test failure, build break, or unclear symptom | `sks-investigate` | Root cause before any edit |
| A change to code, config, or docs | `sks-dev` | The local dev loop end to end |
| Authoring conventions for the files being edited | `sks-edit` | Umbrella over `sks-edit-<subject>` |
| An interface or landing page | `sks-design` | Interface design before build |
| A trivial change the user names as such | `sks-fastlane` | Merged on the fast lane |
| An uncertain result to probe before promoting a change | `sks-adversarial` | Disposable sandbox |
| A finding or RFC outcome to test as a hypothesis | `sks-experiment` | Experiment loop |
| An RFC before an issue exists | `sks-discussion` | Pre-issue convergence |
| Triage of an existing discussion | `sks-discussion-triage` | Category and conversion to an issue |
| Opening an issue | `sks-issue` | Problem statement and gate ledger |
| Iterating an issue to convergence | `sks-issue-refine` | Research comments before the PR |
| Triage of an existing issue | `sks-issue-triage` | Type, labels, board, milestone |
| Sweeping a repo, org, or notification queue for untriaged items | `sks-triage` | Cross-scope triage sweep |
| Sweeping unread GitHub notifications | `sks-triage-notification` | Notification queue |
| Release milestones across org repos | `sks-milestone` | nixpkgs-aligned milestone trains |
| A milestone from a goal | `sks-plan` | Dependency-ordered unit set |
| Opening a PR | `sks-pr` | Push, title, issue linkage |
| Draft-to-ready flip | `sks-pr-ready` | Human review request |
| Triage of an existing PR | `sks-pr-triage` | Labels, assignee, milestone |
| Resolving a PR's review threads | `sks-pr-resolve` | Review rounds, with proof |
| A review of a diff or PR | `sks-review` | Review mechanics |
| Comments: read, write, update, moderate | `sks-comment` | Cross-surface comment text |
| Hiding or unhiding a comment | `sks-moderate` | Moderation |
| Landing a green PR or a stack | `sks-land` | Merge gates |
| jj conflicts or divergent changes | `sks-converge` | Resolve until pushable |
| Rebasing a stack onto moved main | `sks-restack` | Stack rebase |
| Splitting an oversized commit | `sks-split` | One unit per commit |
| One unit in an isolated workspace | `sks-delegate` | Mandatory entry to implementation |
| N units in parallel | `sks-async` | Fan-out in one repo |
| Units needing other machines or capabilities | `sks-swarm` | Cross-machine fan-out |
| One instruction over many targets | `sks-bulk` | Enumerable batch |
| A gh operation under another identity | `sks-sudo` | Identity switch |
| Board state, cards, fields | `sks-project` | Project board writes |
| In-repo docs and wiki for a project | `sks-doc` | `docs/` and wiki sync |
| Fleet or org health: security, Flux, CI, hosts | `sks-audit` | Umbrella over `sks-audit-<surface>` |
| Repo creation or first protections | `sks-repo` | Org repo bootstrap |
| A release or a backport | `sks-release` | Cutting and backporting |
| A new skill, or reworking one | `sks-edit-skill` | Catalog authoring |
| A verified snippet worth keeping | `sks-gist` | Gist reuse |
| Closing out a loop with a report | `sks-tldr` | End-of-loop block |

The coordination ladder is one-way and takes the minimum rung that fits:
`sks-delegate` — one unit; `sks-async` — N parallel units, one repo;
`sks-swarm` — units needing different machines or capabilities.

Agent-substrate skills sit outside the task lifecycle and load by name when
their trigger fires: `sks-curate`, `sks-selfupdate`, `sks-evolve`, `sks-gc`.

A multi-family task runs the lifecycle order and loads each skill only when
its stage starts: `sks-discussion` → `sks-issue` → `sks-plan` →
`sks-delegate` → `sks-edit` → `sks-commit` → `sks-pr` → `sks-review` →
`sks-land` → `sks-tldr`. `sks-dev` owns that order for a single code change;
`sks-iterate` owns it across board cards.

## Procedure

1. Match the task to a row of the route table; when two rows fit, take the
   earlier lifecycle stage and let that skill point onward.
2. Read the org reference for the org in play — for shikanime repos,
   `references/shikanime.md`.
3. Run the assumption probes above before any unit; report unmet ones as
   blockers.
4. Load the matched skill and stop. When a sibling skill's instructions
   contradict the doctrine here, the doctrine wins and the conflict is filed
   as an upstream issue.

## Pitfalls

- Routing from the description alone: a sibling's description names its
  surface, its body owns the procedure — load it before acting.
- Citing a sibling skill's `references/<org>.md` as an org-neutral fact —
  those files are org-specific by convention.
- Treating an unprobed assumption as true: an expired gh token or missing
  push right invalidates every downstream step, so probe first.
- Inventing org facts the reference file does not carry; probe the live
  repo instead and update the reference with what the probes return.

## Verification

```bash
gh api user --jq .login
gh api repos/<org>/<repo> --jq .permissions.push
test -d .jj && jj log -r 'main@origin' -n 1 --no-graph -T 'commit_id.short()'
```

## See also

- `docs/agent-workflow.md` — load when the task spans several `sks-*` skills
  or needs the full family map and coordination ladder.
- `sks-dev` — the full dev loop this router underpins.
- `sks-delegate` — the isolation entry every unit passes through.
- `sks-commit` / `sks-land` — the commit and landing shapes.
