# Agent Workflow

Every skill in this catalog carries the sks- prefix and shares one
doctrine from sks-harness. This document maps them by concern so an agent
can reach the right skill without loading the whole catalog; the count
lives in `skills.json`, never in prose.

## Loading levels

Content loads at three levels. Design around the levels, not around topics.

| Level | Content | When loaded | Cost |
| --- | --- | --- | --- |
| 1 | name and description | Always, at startup | ~chars/4 + 25 tokens |
| 2 | SKILL.md body | When the skill triggers | Keep under ~5k tokens |
| 3 | references/, scripts/ | On demand while executing | What is read |

Read a level-3 file only when its load condition fires. The body that points at
the file states the condition. A generic pointer does not count.

## Family map

Read the group that matches the task. Load one skill from that group, then
follow its own pointers. Every entry below carries its load condition in the
description.

### Start and loop

Open here when a task enters the family. These skills own the doctrine and the
pick-next-step decision.

- `sks-harness` — Use when working in a target org's repos or operating the
  agent harness (Hermes or Mistral Vibe): the ecosystem map, environment
  facts, and harness references every workflow skill builds on.
- `sks-task` — Use when a task, todo, timeline, kanban card, or GitHub
  tasklist needs a home or a runner: classify it by lifetime and audience,
  then route it to the surface and skill that owns it.
- `sks-dev` — Use when running the local dev loop in a target org's repos:
  branching in a fresh git worktree, push-to-origin, branch tracking, and
  landing via a plain PR merge or direct push.
- `sks-iterate` — Use when running a board-driven work loop across cards: pull
  the next card, apply the coordination ladder per card, stop on empty column,
  BLOCKED parking, or budget exhaustion.
- `sks-tldr` — Use when closing a work loop with a status block, or when a
  body of work needs a durable analytical report: emit the fixed block so
  status, evidence, and handoff stay uniform, or measure a migration, incident,
  comparison, or architecture decision from real snapshots.

### Converge and plan

Open here before implementation. These skills settle the problem, cut the unit
set, and track the board.

- `sks-discussion` — Use when opening an RFC Discussion in the target org as the
  pre-issue stage: converge on the problem, then derive the issue.
- `sks-triage` — Use when triaging an existing org discussion:
  category, body shape, Q&A answer, and conversion to an issue.
- `sks-plan` — Use when planning a milestone from a goal or a single unit:
  converge direction, decompose into dependency-ordered units, fill the
  milestone with triaged, boarded issues ready for sks-iterate.
- `sks-issue` — Use when opening an issue in an org repo: body is the problem
  statement, acceptance criteria as a command-decidable tasklist.
- `sks-issue-refine` — Use when iterating a problem to convergence inside its
  GitHub issue via research and comments before deriving the PR.
- `sks-triage` — Use when triaging an existing org issue: assign type,
  labels, assignee, milestone, project, relationships, and fields; close with
  rationale if not workable.
- `sks-project` — Use when tracking issue/PR advancement on an org board:
  resolve the board from context or provision one, set Status to the real phase,
  audit drift.
- `sks-hypothesis` — Use when a goal rests on an unproven belief before any
  planning: state the hypothesis, run the experiment, record the verdict, and
  hand only confirmed outcomes to sks-plan. The entrypoint of plan iteration;
  `sks-plan` and `sks-iterate` route unjustified work here.
- `sks-evolve` — Use when evolving the agent substrate without a hand-named
  target: mine experience for signals, evolve skills, profiles, memory,
  conventions, cron, or config, and repeat the fitness loop.
- `sks-design` — Use when designing or redesigning an interface — landing page,
  app screen, dashboard, deck, or report — with a taste anchor, a real component
  system, and screenshot verification.
- `sks-milestone` — Use when provisioning, assigning or auditing GitHub
  milestones: milestone shape and title convention, release planes per org,
  drift audit, rename backfill.

### Isolate and work

Open here when work needs a clean workspace. These skills own isolation, stacks,
conflicts, and cleanup.

- `sks-delegate` — Use when isolating one unit of work in a fresh git worktree
  — the mandatory entry to implementation for every unit, so concurrent WIP
  never folds in and branches/pushes stay scoped.
- `sks-task` — Use when a task, todo, timeline, kanban card, or GitHub tasklist
  needs a home or a runner: classify it by lifetime and audience, then route it
  to the surface and skill that owns it.
- `sks-swarm` — Use when distributing a task across a cluster of agents over A2A
  — route by capability need, machine resource, and runner pressure, optionally
  in a disposable sks-adversarial sandbox.
- `sks-converge` — Use when a branch needs restacking onto moved origin/main,
  merge conflicts or a diverged branch block the repo, or a PR's review
  threads, DoD ledger, and red required checks need reconciliation before
  landing.
- `sks-split` — Use when one commit or in-flight stack has grown multiple
  responsibilities and must be split into parallel sibling units or a
  parent/child stack, per unit pair by dependency.
- `sks-gc` — Use when reclaiming resources leaked by agent workflows: dangling
  git branches, skill-created worktrees, leftover working-copy dirs, stale
  merged branches, and branch-cleanup cron on automata.

### Investigate and author

Open here to find a root cause or write a change. These skills own evidence,
authoring rules, and bulk edits.

- `sks-investigate` — Use when investigating a bug, test failure, build break,
  or unexpected behavior — find root cause, form a hypothesis, and propose a
  solution, never apply the fix itself.
- `sks-adversarial` — Use when probing uncertain results in a disposable sandbox
  — large investigation, development, debugging, testing, UAT, white-room, or
  data validation before promoting a change.
- `sks-edit` — Use when a write-phase change needs authoring conventions: the
  umbrella under `skills/software-development/` routes to the matching
  `sks-edit-<subject>`
  skill (`sks-edit-ts`, `sks-edit-nix`, `sks-edit-skill`,
  `sks-edit-sops-secrets`, `sks-edit-kubernetes-manifests`, `sks-edit-text`,
  `sks-edit-github-text`).
- `sks-curate` — Use when updating, improving, compressing, or token-optimizing
  a skill or profile in a skills catalog: rework the body, tighten it, refresh
  evals, and keep it loadable.
- `sks-bulk` — Use when applying one instruction to many targets — repos,
  issues, PRs, orgs, or any enumerable agentic batch: enumerate targets, drive
  the batch from a plan file, and verify every result.
- `sks-audit` — Use when auditing fleet or org health: the umbrella under
  `skills/security/` routes each surface to its `sks-audit-<surface>` skill
  (github-security, redteam, ci-failures, alertmanager, flux,
  kubernetes-events, fleet-host-health, sdlc-efficiency, security,
  resource-efficiency) — read the surface, dedup, file findings, fastlane
  fixes.
- `sks-watch` — Use when a pull request, check run, or issue must be
  watched to a terminal state before the next act: one bounded script,
  distinct exits, the discharge left to the runner.
- `sks-maintenance` — Use when maintaining the org's repos, fleet, and runtimes:
  renovate and language dependency bumps, nixpkgs/runtime upgrades, and the
  issue → PR → land → post-merge validation loop.

### Commit, PR, and land

Open here to move a finished unit onto main. These skills own the commit, the
PR, review, and the merge gate.

- `sks-commit` — Use when committing in a target-org repo: plain-English
  imperative titles and repo-enforced hooks (gitlint, DCO) win.
- `sks-pr` — Use when opening a PR in a target-org repo: push to origin, --head
  org:branch, plain-English title, issue linkage, parity with commit.
- `sks-pr-ready` — Use when switching an org PR from draft to ready for human
  review: verify CI green on the pushed head, first review done, triage
  complete, body reconciled with the diff, then gh pr ready.
- `sks-triage` — Use when triaging an existing org PR: labels, assignee,
  milestone, and reviewers.
- `sks-converge` — Use when resolving a PR's review conversations, including
  CodeRabbit review comments, checking the DoD ledger, and reconciling before
  merge (no merge itself).
- `sks-review` — Use when reviewing code, a diff, a PR, or an issue — including
  unattended org-repo reviews: route by surface to the PR, issue, nixpkgs,
  NixOS-module, or catalog-skill topic.
- `sks-land` — Use when landing a target-org PR after reconciliation
  (sks-converge) and review approval gates pass; closes the linked issue
  deliberately.
- `sks-fastlane` — Use when the user designates a change as trivial and asks for
  an expedited merge: run the eligibility gate, then merge once CI is green.
- `sks-repo` — Use when creating a new org repo: apply the 5-ruleset protection
  template, bootstrap the devlib devenv scaffold, and tag v0.1.0.
- `sks-release` — Use when cutting a release of the skills catalog: verify green
  main, bump manifest versions, signed tag, published notes, RC pre-release when
  unproven.
- `sks-selfupdate` — Use when the whole skills catalog needs the curate, land,
  and resync pass: audit every skill, curate the defects, ship one PR, resync
  local Hermes agents.
- `sks-sudo` — Use when a gh operation must run under a different org identity:
  lock, switch to the agent account, confirm the flip, restore the operator.

### Documentation and communications

Open here to write project knowledge or handle GitHub conversations. These
skills own docs, wiki, and notices.

- `sks-doc` — Use when documenting a project's technical knowledge in its
  in-repo docs/ and GitHub wiki: writing canonical docs/, enabling and indexing
  the wiki, and syncing both after a behavior-changing PR.
- `sks-comment` — Use when reading, writing, updating, or moderating comments on
  issues, PRs, or discussions: cross-surface extraction, the directed-value bar,
  the look-back loop, and update/rectification routing.
- `sks-moderate` — Use when hiding, unhiding, or moderating comments on GitHub
  issues, PRs, or discussions, or locking and unlocking conversations:
  Hide-feature classifiers and GraphQL mutations, REST conversation locks,
  verification.
- `sks-triage` `references/notification-sweep.md` — sweeping unread
  GitHub notifications: filter
  noise, act on the answerable, mark processed threads read, never re-report a
  thread.
- `sks-triage` — Use when sweeping a repo, org, or notification queue for
  untriaged work: scan, assign empty context-derivable fields, requalify
  items whose evidence moved, file systemic findings.
- `sks-gist` — Use when a verified command, script, config, or output would be
  retyped or re-derived later — publish it as a gist for DRY reuse and link it
  from the artifact that motivated it.

## Board substrate

The harness kanban board is this family's live execution state. Three ledgers,
one role each: the GitHub issue is the contract (problem statement, acceptance
criteria), the kanban card is the live state (`todo` → `ready` → `running` →
`done`/`blocked`), and the PR is the artifact. One card per unit of work —
the card references the issue, it never restates it.

Cards are created when a unit becomes executable: `sks-plan` fills the board
from the unit table, `sks-iterate` pulls from it, and the gateway dispatcher
spawns the assigned profile in an isolated workspace for every `ready` card.
Dependency edges (`kanban_link`) are the scheduler — a card auto-promotes when
its parents close — and time- or event-gated units park via `kanban_schedule`
instead of being polled. A card closes only on verified evidence:
`kanban_complete` metadata carries the changed files and PR link, and a child
self-report is never proof. When the harness has no kanban, each skill degrades
gracefully to the issue/`todo` ledger.

## Coordination ladder

Use the smallest rung that fits the unit count and the infrastructure.

- `sks-delegate` for one unit in one fresh workspace.
- `sks-task` fan-out for N parallel units in one repo.
- `sks-swarm` for units that need different machines or capabilities.

Every rung runs on the board substrate: units above a single session's
lifetime exist as cards, so an interrupted wave resumes from board state,
not from memory.

Escalation is one way. Never spin a swarm for one unit, and never fan out before
the issue ledger is settled.

## See also

- `docs/authoring-practices.md` — the rules for authoring and compressing these
skills.
- `sks-harness` — the shared doctrine and the environment probes.
