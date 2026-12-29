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

## Roles and dependencies

Each skill declares how it is reached and what it needs, in its frontmatter
under `metadata.catalog`.

- `role: direct` — a user or a schedule starts it. No skill depends on it.
- `role: transient` — other skills load it as a step. It is not a starting
  point, but it must be installed for the skills that use it.
- `role: both` — a user can start it, and other skills load it too.
- `depends_on` — the skills this one loads, or hands work to, to finish its
  own run. A skill it only routes away to, or names as the next stage, is not
  a dependency; that belongs in See also.

Every skill also relies on two baseline skills, which `depends_on` lists only
when a step uses more than the baseline: `sks-harness` for environment facts
and `sks-task` for the execution ledger. Their tables route to the skill that
owns each surface, and that is not a dependency either.

Dependencies never form a loop. `scripts/catalog-audit.py` in `sks-curate` fails
one, and fails a step that loads another skill's file without declaring it. To
break a loop:

- Two skills need the same rule: move the rule to the lower skill, or to a
  baseline skill, and point both at it.
- A skill reads what an earlier stage produced: read the record (the issue, the
  board card, the branch), not the skill that wrote it.
- A policy decides when a skill runs: the policy skill loads the other one,
  never the reverse. `sks-autopilot` works this way.

`related_skills` keeps its wider meaning: every dependency plus the neighbours
worth knowing. The table is generated; after a change to a role or a
dependency, replace it with the output of:

```bash
cd skills/autonomous-ai-agents/sks-curate
python3 scripts/catalog-audit.py --roles ../../..
```

| Skill | Role | Depends on | Used by |
| --- | --- | --- | --- |
| `sks-adversarial` | both | `sks-delegate`, `sks-gc`, `sks-investigate`, `sks-task` | `sks-audit`, `sks-hypothesis`, `sks-swarm` |
| `sks-audit` | direct | `sks-adversarial`, `sks-edit`, `sks-fastlane`, `sks-issue`, `sks-sweep`, `sks-task`, `sks-triage` | none |
| `sks-autopilot` | direct | `sks-converge`, `sks-delegate`, `sks-gc`, `sks-pr`, `sks-review`, `sks-schedule` | none |
| `sks-bonjour` | direct | `sks-humanize`, `sks-issue`, `sks-tldr`, `sks-triage` | none |
| `sks-bulk` | both | `sks-commit`, `sks-land`, `sks-pr`, `sks-task` | `sks-milestone` |
| `sks-comment` | both | `sks-edit`, `sks-review` | `sks-dev`, `sks-discussion`, `sks-fastlane`, `sks-hypothesis`, `sks-issue`, `sks-iterate` |
| `sks-commit` | both | `sks-edit` | `sks-bulk`, `sks-delegate`, `sks-dev`, `sks-land`, `sks-maintenance`, `sks-pr`, `sks-release`, `sks-split` |
| `sks-converge` | both | `sks-delegate`, `sks-gc`, `sks-investigate`, `sks-watch` | `sks-autopilot`, `sks-land`, `sks-pr` |
| `sks-curate` | both | `sks-delegate`, `sks-dev`, `sks-edit`, `sks-issue`, `sks-land`, `sks-pr`, `sks-project`, `sks-review`, `sks-swarm`, `sks-task` | `sks-learn` |
| `sks-delegate` | transient | `sks-commit`, `sks-gc`, `sks-project`, `sks-task` | `sks-adversarial`, `sks-autopilot`, `sks-converge`, `sks-curate`, `sks-dev`, `sks-iterate`, `sks-learn`, `sks-maintenance`, `sks-split` |
| `sks-design` | direct | none | none |
| `sks-dev` | both | `sks-comment`, `sks-commit`, `sks-delegate`, `sks-discussion`, `sks-edit`, `sks-gc`, `sks-issue`, `sks-issue-refine`, `sks-land`, `sks-plan`, `sks-pr`, `sks-project`, `sks-review`, `sks-swarm`, `sks-task`, `sks-triage` | `sks-curate`, `sks-iterate`, `sks-learn` |
| `sks-discussion` | both | `sks-comment`, `sks-edit`, `sks-triage` | `sks-dev`, `sks-plan` |
| `sks-doc` | both | none | `sks-investigate` |
| `sks-edit` | transient | none | `sks-audit`, `sks-comment`, `sks-commit`, `sks-curate`, `sks-dev`, `sks-discussion`, `sks-humanize`, `sks-issue`, `sks-learn`, `sks-maintenance`, `sks-pr`, `sks-release`, `sks-review`, `sks-triage` |
| `sks-fastlane` | both | `sks-comment`, `sks-land`, `sks-triage` | `sks-audit` |
| `sks-gc` | both | `sks-sweep` | `sks-adversarial`, `sks-autopilot`, `sks-converge`, `sks-delegate`, `sks-dev`, `sks-swarm` |
| `sks-gist` | direct | none | none |
| `sks-harness` | both | none | every skill |
| `sks-humanize` | both | `sks-edit` | `sks-bonjour`, `sks-tldr` |
| `sks-hypothesis` | both | `sks-adversarial`, `sks-comment`, `sks-issue`, `sks-triage` | `sks-plan` |
| `sks-investigate` | both | `sks-doc`, `sks-task` | `sks-adversarial`, `sks-converge`, `sks-iterate` |
| `sks-issue` | both | `sks-comment`, `sks-edit`, `sks-triage` | `sks-audit`, `sks-bonjour`, `sks-curate`, `sks-dev`, `sks-hypothesis`, `sks-land`, `sks-maintenance`, `sks-plan`, `sks-pr` |
| `sks-issue-refine` | both | `sks-task` | `sks-dev`, `sks-iterate`, `sks-maintenance`, `sks-pr` |
| `sks-iterate` | direct | `sks-comment`, `sks-delegate`, `sks-dev`, `sks-investigate`, `sks-issue-refine`, `sks-land`, `sks-milestone`, `sks-plan`, `sks-project`, `sks-task` | none |
| `sks-land` | both | `sks-commit`, `sks-converge`, `sks-issue`, `sks-project`, `sks-sudo`, `sks-task` | `sks-bulk`, `sks-curate`, `sks-dev`, `sks-fastlane`, `sks-iterate`, `sks-maintenance`, `sks-release`, `sks-split` |
| `sks-learn` | direct | `sks-curate`, `sks-delegate`, `sks-dev`, `sks-edit` | none |
| `sks-maintenance` | direct | `sks-commit`, `sks-delegate`, `sks-edit`, `sks-issue`, `sks-issue-refine`, `sks-land`, `sks-plan`, `sks-pr`, `sks-project`, `sks-review`, `sks-triage` | none |
| `sks-milestone` | both | `sks-bulk`, `sks-task`, `sks-triage` | `sks-iterate`, `sks-plan`, `sks-release` |
| `sks-plan` | both | `sks-discussion`, `sks-hypothesis`, `sks-issue`, `sks-milestone`, `sks-project`, `sks-task`, `sks-tldr`, `sks-triage` | `sks-dev`, `sks-iterate`, `sks-maintenance` |
| `sks-pr` | both | `sks-commit`, `sks-converge`, `sks-edit`, `sks-issue`, `sks-issue-refine`, `sks-review`, `sks-sudo`, `sks-triage` | `sks-autopilot`, `sks-bulk`, `sks-curate`, `sks-dev`, `sks-maintenance`, `sks-split` |
| `sks-project` | both | `sks-task`, `sks-tldr` | `sks-curate`, `sks-delegate`, `sks-dev`, `sks-iterate`, `sks-land`, `sks-maintenance`, `sks-plan`, `sks-repo`, `sks-schedule` |
| `sks-release` | direct | `sks-commit`, `sks-edit`, `sks-land`, `sks-milestone` | none |
| `sks-repo` | direct | `sks-project` | none |
| `sks-review` | both | `sks-edit` | `sks-autopilot`, `sks-comment`, `sks-curate`, `sks-dev`, `sks-maintenance`, `sks-pr` |
| `sks-schedule` | both | `sks-project`, `sks-sweep`, `sks-task` | `sks-autopilot` |
| `sks-split` | direct | `sks-commit`, `sks-delegate`, `sks-land`, `sks-pr`, `sks-task` | none |
| `sks-sudo` | transient | none | `sks-land`, `sks-pr` |
| `sks-swarm` | both | `sks-adversarial`, `sks-gc`, `sks-task` | `sks-curate`, `sks-dev` |
| `sks-sweep` | both | none | `sks-audit`, `sks-gc`, `sks-schedule` |
| `sks-task` | both | none | every skill |
| `sks-tldr` | both | `sks-humanize` | `sks-bonjour`, `sks-plan`, `sks-project` |
| `sks-triage` | both | `sks-edit` | `sks-audit`, `sks-bonjour`, `sks-dev`, `sks-discussion`, `sks-fastlane`, `sks-hypothesis`, `sks-issue`, `sks-maintenance`, `sks-milestone`, `sks-plan`, `sks-pr` |
| `sks-watch` | both | none | `sks-converge` |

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
  hits merge conflicts or has diverged, or a PR's review threads, DoD ledger,
  and red required checks need reconciling before landing.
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
  body routes the edited file to one topic under its `references/` (`ts.md`,
  `nix.md`, `skill.md`, `sops-secrets.md`, `kubernetes-manifests.md`,
  `text.md`, `github-text.md`, `markdown-prose.md`).
- `sks-curate` — Use when updating, improving or compressing a skill or profile,
  or running the whole-catalog pass: rework the body, refresh evals, ship one
  PR, resync local Hermes agents.
- `sks-bulk` — Use when applying one instruction to many targets — repos,
  issues, PRs, orgs, or any enumerable agentic batch: enumerate targets, drive
  the batch from a plan file, and verify every result.
- `sks-audit` — Use when auditing fleet or org health: the body routes each
  surface to its topic under `references/` (security alerts, redteam, CI
  failures, alerting, Flux, Kubernetes events, host health, and more) — read
  the surface, dedup, file findings, fastlane fixes.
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
- `sks-pr` — Use when opening a PR in a target-org repo or taking its draft to
  ready for human review: push to origin, bare --head, issue linkage, isolation
  gate, opens as a draft, ready gate.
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
- `sks-sudo` — Use when a gh operation must run under a different org identity:
  lock, switch to the agent account, confirm the flip, restore the operator.

### Documentation and communications

Open here to write project knowledge or handle GitHub conversations. These
skills own docs, wiki, and notices.

- `sks-doc` — Use when documenting a project's technical knowledge in its
  in-repo docs/ and GitHub wiki: writing canonical docs/, enabling and indexing
  the wiki, and syncing both after a behavior-changing PR.
- `sks-comment` — Use when reading, writing, updating, hiding or moderating
  comments on issues, PRs, or discussions, or locking a conversation:
  extraction, the directed-value bar, look-back, Hide classifiers.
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

The harness kanban board is the live execution state when it exists. Keep
three ledgers distinct: a GitHub issue is an external contract only when one
exists, a kanban card is durable live state, and a PR is the artifact. Do not
create a forge issue or sub-issue tree to split internal harness work. Task
splitting stays in the harness: inline session, `delegate_task`, todo/kanban,
or threads as appropriate. A PR may open without a linked issue; link an
existing issue when present. An issue-originated webhook continues the
existing issue/card with idempotency and coalescing instead of minting another
unit.

Create a card only when a unit must outlive the session, needs an audit trail,
belongs to another profile, or must survive a parent crash. Dependency edges
(`kanban_link`) are the scheduler. A card closes only on verified evidence:
`kanban_complete` metadata carries the changed files and PR link, and a child
self-report is never proof. When the harness has no kanban, degrade to the
execution ledger/todo state; do not fall back to creating forge issues.

## Coordination ladder

Use the smallest rung that fits the unit:

- Inline main thread for small units, lookups, decisions, and final
  verification.
- `delegate_task` for one bounded leaf or parallel internal work; the artifact
  and evidence return to the parent.
- Durable card or thread only across session, profile, audit, or crash
  boundaries.
- Forge issue tree only for externally visible decomposition or an explicit
  user request.
- `sks-swarm` only for cross-machine or capability needs.

Every rung keeps one execution ledger; the parent verifies child evidence.
Never spin a swarm for one unit, and never require an issue ledger before
internal fan-out.

## Time-to-prod and reliability metrics

Read `sks-audit` `references/sdlc-efficiency.md` for delivery metrics and
`sks-maintenance` `references/reliability-metrics.md` for incident and recovery
timing. Track time-to-prod, the MTTR family, SLI/SLO, and error budget only
when service-specific sources exist; never infer values from PR latency or
watch timeouts.

## See also

- `docs/authoring-practices.md` — the rules for authoring and compressing these
skills.
- `sks-harness` — the shared doctrine and the environment probes.
