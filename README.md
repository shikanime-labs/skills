# Skills

A curated catalog of self-improved agent skills for
[Hermes](https://hermes-agent.nousresearch.com/docs) and compatible agents.

This catalog encodes **one org-agnostic workflow** distilled from practice,
covering the full lifecycle: **discussion → issue → issue comments → PR**,
with proven-done gates, assumption validation, jj-workspace parallel fan-out,
and stacked PR landing. Organization-specific conventions (shikanime,
cloud-pi-native, upstream nixpkgs review) live behind per-skill references
and load only when working in that org's repos.

## Quick Start

### Install via npx skills (Claude Code, Codex, Cursor, OpenCode, …)

[skills.sh](https://skills.sh/) is the open agent skills registry. Install any
skill from this repo:

```bash
# List available skills
npx skills add shikanime-labs/skills --list

# Install all skills globally (add -y to skip confirmation)
npx skills add shikanime-labs/skills -g

# Install a specific skill
npx skills add shikanime-labs/skills --skill sks-dev -g

# Install all skills for specific agents
npx skills add shikanime-labs/skills -g -a claude-code -a cursor
```

### Install as a Hermes skill source

Add the repo as a tap:

```bash
# Add as a tap
hermes skills tap add shikanime-labs/skills

# Verify loaded skills
hermes skills list
```

### Install individual skills

```bash
# Install a single skill from the tap
hermes skills install shikanime-labs/skills/software-development/sks-dev

# Or copy manually
cp -r skills/software-development/sks-dev ~/.hermes/skills/sks-dev
```

### Install via npm

```bash
# Install as an npm package (skills are bundled via the agents field)
npm install @shikanime-labs/skills

# Then export to your agent's skill directory
npx agents export --target claude
```

The `agents` field in `package.json` and the `skills.json` manifest at the repo
root enable discovery by npm-based skill managers. Both list the skills below.

## One Workflow, Per-Org Flavors

One lifecycle everywhere — **discussion → issue → issue comments → PR**. The
issue body is the problem statement, acceptance criteria are a
command-decidable tasklist (the gate ledger), the PR proves it. Skill bodies
are org-neutral; organization-specific conventions load on demand from
per-skill references:

- `references/shikanime.md` — shikanime defaults (plain-English
  commits, Automata co-author trailer, plain `gh pr` landing).
- `references/cloud-pi-native.md` — cloud-pi-native overrides (French
  artifacts, conventional commits, Release Please, console specifics).

Shared doctrine:

1. **Issue-first** — a PR always solves an issue; findings go in issue
   comments.
2. **Repo templates override the defaults.** When a repo ships
   `.github/ISSUE_TEMPLATE` or a PR template, bodies conform to its sections
   verbatim; without one the `# Problem`/`## Acceptance` (issue) and
   `# Why`/`## What`/`## References` (PR) shapes apply.
3. **Done is proven, not asserted** — every landing claim is verified against
   real command output; a red check is surfaced, never `--admin`'d past.
4. **Validate assumptions before work** — probe identity, push rights,
   toolchain, and issue existence; report `BLOCKED:` with evidence and a
   recovery path rather than silently narrowing scope.
5. **Parallelize in a graph** — `sks-async` splits multi-unit work into jj
   workspaces (fan-out), joins with multi-parent commits, lands as independent
   PRs or stacked chains.
6. **Many-to-many linkage** — link PRs to issues via Development metadata
   (`addCloseIssueReferences`), never a closing keyword in the body; close
   deliberately after verifying the ledger.

## What's Here

All skills follow the [Agent Skills](https://agentskills.io/specification)
specification, compatible with the
[Hermes format](https://hermes-agent.nousresearch.com/docs). Skills live in
five subdirectories named after the Hermes built-in categories:
`skills/devops/` (operates a running system: release, backport, landing,
maintenance), `skills/software-development/` (operates on code: authoring
families, the local code loop, and the GitHub review loop),
`skills/security/` (audit surfaces), `skills/productivity/` (operates on
information about work: planning, reporting, context), and
`skills/autonomous-ai-agents/` (agent orchestration and substrate); the
`path` fields in `skills.json` and `package.json` point into them. File by
what a skill operates on — see Categorization in
[authoring practices](docs/authoring-practices.md).

### Devops

Operates a running system: release, landing, maintenance, sweeps.

| Skill | Description |
| --- | --- |
| `sks-land` | Use when landing a target-org PR after reconciliation by sks-converge and review approval gates pass; closes the linked issue deliberately. |
| `sks-maintenance` | Use when maintaining the org's repos, fleet, and runtimes: renovate and language dependency bumps, nixpkgs/runtime upgrades, and the issue → PR → land → post-merge validation loop. |
| `sks-release` | Use when cutting a release of the skills catalog: verify green main, bump manifest versions, signed tag, published notes, RC pre-release when unproven. |
| `sks-repo` | Use when creating a new org repo: apply the 5-ruleset protection template, bootstrap the devlib devenv scaffold, and tag v0.1.0. |
| `sks-schedule` | Use when creating, editing, or auditing Hermes cron jobs: job naming, prompt shape, the producer contract, toolsets, continuity, idempotency keys, and one-shot cleanup. |
| `sks-sweep` | Use when running or authoring a sweep — cron fleet audits, repo hygiene, notification scans: the silent-when-green contract, two-pass applies, and the traps that silently zero a sweep. |

### Software development

Operates on code: authoring families, the local loop, the GitHub review loop.

| Skill | Description |
| --- | --- |
| `sks-comment` | Use when reading, writing, updating, or moderating comments on issues, PRs, or discussions: cross-surface extraction, the directed-value bar, the look-back loop, and update/rectification routing. |
| `sks-commit` | Use when committing in a target-org repo: plain-English imperative titles and repo-enforced hooks such as gitlint or DCO win. |
| `sks-converge` | Use when a jj stack needs restacking onto moved main, conflicts or divergent changes block the repo, or a PR's review threads, DoD ledger, and red required checks need reconciliation before landing. |
| `sks-design` | Use when designing or redesigning an interface — landing page, app screen, dashboard, deck, or report — with a taste anchor, a real component system, and screenshot verification. |
| `sks-dev` | Use when running the local dev loop in a target org's repos: branching in a fresh jj workspace, push-to-origin, jj bookmark tracking, and landing via plain gh pr merge or direct push. |
| `sks-discussion` | Use when opening an RFC Discussion in the target org as the pre-issue stage: converge on the problem, then derive the issue. |
| `sks-edit` | Use when a write-phase change needs authoring conventions: match edited files to a topic in the index and load its reference (TypeScript, Nix, secrets, manifests, prose, GitHub text, skills). |
| `sks-fastlane` | Use when the user designates a change as trivial and asks for an expedited merge: run the eligibility gate — risk label first — then merge once CI is green. |
| `sks-humanize` | Use when prose reads as AI output — strip the tells and restore a human voice. |
| `sks-hypothesis` | Use when a goal rests on an unproven belief before any planning: state the hypothesis, run the experiment, record the verdict, and hand only confirmed outcomes to sks-plan. |
| `sks-investigate` | Use when investigating a bug, test failure, build break, or unexpected behavior — find root cause, form a hypothesis, and propose a solution, never apply the fix itself. |
| `sks-issue` | Use when opening an issue in an org repo: body is the problem statement, acceptance criteria as a command-decidable tasklist; owns the create → triage order. |
| `sks-issue-refine` | Use when iterating a problem to convergence inside its GitHub issue via research and comments before deriving the PR. |
| `sks-milestone` | Use when provisioning, assigning or auditing GitHub milestones: milestone shape and title convention, release planes per org, drift audit, rename backfill. |
| `sks-moderate` | Use when hiding, unhiding, or moderating comments on GitHub issues, PRs, or discussions, or locking conversations: Hide-feature classifiers, GraphQL mutations, REST locks, verification. |
| `sks-pr` | Use when opening a PR in a target-org repo: push to origin, bare --head, plain-English title, issue linkage, isolation gate, opens as a draft. |
| `sks-pr-ready` | Use when switching an org PR from draft to ready for human review: verify CI green on the pushed head, first review done, triage complete, body reconciled with the diff, then gh pr ready. |
| `sks-project` | Use when tracking issue/PR advancement on an org board: resolve the board from context or provision one, set Status to the real phase, audit drift. |
| `sks-review` | Use when reviewing code, a diff, a PR, or an issue — including unattended org-repo reviews: route by surface to the PR, issue, nixpkgs, NixOS-module, or catalog-skill topic. |
| `sks-split` | Use when one commit or in-flight stack (jj or plain git) has grown multiple responsibilities and must be split into parallel sibling units or a parent/child stack, per unit pair by dependency. |
| `sks-triage` | Use when triaging org issues, PRs, discussions, or notification queues: sweep a repo or org, assign empty context-derivable fields, close unworkable items, requalify when evidence moved. |

### Security

Audit surfaces around the sks-audit umbrella.

| Skill | Description |
| --- | --- |
| `sks-audit` | Use when auditing fleet or org health: security alerts, redteam, CI failures, alerting, Flux readiness, k8s events, SDLC efficiency, source-code audits — dedup, file findings, fastlane fixes. |

### Productivity

Operates on information about work: planning, reporting, context.

| Skill | Description |
| --- | --- |
| `sks-bonjour` | Use when the operator asks for the morning brief or the day's opening state: collect overnight signals, classify, present the decision brief, route actions. |
| `sks-context` | Use when working in a target org's repos or operating the agent harness (Hermes or Mistral Vibe, AutoClaw, dsh): the ecosystem map, environment facts, and harness references. |
| `sks-doc` | Use when documenting a project's technical knowledge in its in-repo docs/ and GitHub wiki: writing canonical docs/, enabling and indexing the wiki, and syncing both after a behavior-changing PR. |
| `sks-gist` | Use when a verified command, script, config, or output would be retyped or re-derived later — publish it as a gist for DRY reuse and link it from the artifact that motivated it. |
| `sks-iterate` | Use when running a board-driven work loop: pull the next card, apply the coordination ladder, and stop only when done or blocked, or to raise a question or a finding that may derive work. |
| `sks-plan` | Use when planning a milestone from a goal or a single unit: converge direction, decompose into dependency-ordered units, fill the milestone with triaged, boarded issues ready for sks-iterate. |
| `sks-tldr` | Use when closing a work loop with a status block, or when a body of work needs a durable analytical report — migration, incident, comparison, or architecture decision — measured from real snapshots. |

### Autonomous AI agents

Agent orchestration and substrate.

| Skill | Description |
| --- | --- |
| `sks-adversarial` | Use when probing uncertain results in a disposable sandbox — large investigation, development, debugging, testing, UAT, white-room, or data validation before promoting a change. |
| `sks-async` | Use when splitting multi-unit work into parallel, isolated jj workspaces (depth-tree fan-out) and landing as independent plain `gh pr` merges. |
| `sks-bulk` | Use when applying one instruction to many targets — repos, issues, PRs, orgs, or any enumerable agentic batch: enumerate targets, drive the batch from a plan file, and verify every result. |
| `sks-curate` | Use when updating, improving, compressing, or token-optimizing a skill or profile in a skills catalog: rework the body, tighten it, refresh evals, and keep it loadable. |
| `sks-delegate` | Use when isolating one unit of work in a fresh jj workspace — the mandatory entry to implementation for every unit, so concurrent WIP never folds in and bookmarks/pushes stay scoped. |
| `sks-evolve` | Use when evolving the agent substrate without a hand-named target: mine experience for signals, evolve skills, profiles, memory, conventions, cron, or config, and repeat the fitness loop. |
| `sks-gc` | Use when reclaiming resources leaked by agent workflows: dangling jj bookmarks, skill-created workspaces, leftover working-copy dirs, stale merged branches, and the branch-cleanup cron on automata. |
| `sks-selfupdate` | Use when the whole skills catalog needs the curate, land, and resync pass: audit every skill, curate the defects, ship one PR, resync local Hermes agents. |
| `sks-sudo` | Use when a gh operation must run under a different org identity: lock, switch to the agent account, confirm the flip, restore the operator. |
| `sks-swarm` | Use when distributing a task across a cluster of agents over A2A — route by capability need, machine resource, and runner pressure, optionally in a disposable sks-adversarial sandbox. |

### Agent profiles

`profiles/<name>/` carries one Hermes profile distribution per directory
(`distribution.yaml`, `SOUL.md`, `config.yaml`) — the shikanime fleet's
agent personas, versioned like the skills above. Install with:

```bash
hermes profile install --name <name> --force profiles/<name>
```

Each install registers the profile with `hermes profile update` semantics:
persona and settings are distribution-owned; memories, sessions, and
credentials are never touched. Profiles ship no cron jobs; cron ownership
lives in `sks-schedule` and operator-level Hermes cron. Credential values are
blanked in this repo — fill them in after install.

### Plugins

`plugins/<name>/` carries Hermes plugins. From a clone of this repo, install
one and enable it on the current profile:

```bash
hermes plugins install plugins/shikanime
hermes plugins enable shikanime
```

Disable it without removing it:

```bash
hermes plugins disable shikanime
```

`shikanime` blocks a tool call until the session has loaded, through
`skill_view`, the skill that owns it. Every skill it names lives in this
catalog. The plugin follows the standard Hermes plugin layout — a full
`plugin.yaml` manifest, a thin `__init__.py` entry point that only
registers hooks, one flat module per concern, and bundled docs:

```text
plugins/shikanime/
├── plugin.yaml      # manifest: metadata, platforms, tags, provides_hooks
├── __init__.py      # RULES, check_skill_gate, post_completion_receipt, register
└── docs/README.md   # gate-rule reference
```

The rules sit in `RULES` in `plugins/shikanime/__init__.py`:

| Skill | Blocks |
|---|---|
| `sks-context` | the first tool call of a session |
| `sks-design` | `write_file` and `patch` on `.css`, `.scss`, `.tsx`, `.jsx`, `.vue`, `.svelte` and `.html` files |
| `sks-pr` | `gh pr create` and `gh pr edit` |
| `sks-issue` | `gh issue create` |
| `sks-review` | `gh pr review` and `pulls/<n>/reviews` |
| `sks-commit` | `jj describe`, `jj commit` and `git commit` |
| `sks-milestone` | `kanban_create` |

Each rule blocks at most twice per session and path; the third attempt
passes, so a session cannot loop. `uv run pytest` exercises every rule
and fails if `RULES` names a skill the catalog lacks.

### Kanban integration

Kanban workers run inside the gate like any other session, with two
extras:

- **Auto-seed** — a tool call carrying a `task_id` (a dispatched worker)
  counts `sks-context` as loaded, so workers never pay the first-call block.
- **Receipt** — on `kanban_task_completed`, the plugin comments on the
  task with the skills each worker session loaded and the rules that
  gated it before load, posted through `kanban_comment`.

## Development

```bash
nix develop
```

Format Nix files before committing:

```bash
nix fmt
```

Run the test suite before committing:

```bash
uv run pytest
```

Lint and type-check the plugin surface (`plugins/` is strict-typed;
skills scripts and tests keep the repo baseline):

```bash
uv run ruff check .
uv run ty check
```

### Evals

Every skill carries `evals/evals.json` — realistic prompts plus assertions, in
the agentskills.io test-case format. Each entry has a positive case (the skill
should fire) and a negative case (a near-miss that should not). Assertions
check: frontmatter parses, `name` matches the directory, the description is an
imperative `Use when …` / `À utiliser quand …` under 200 characters, no
cross-family prefix leak, body depth, and — against a baseline — description
token recall and body-size ratio. Commit `evals/evals.json` alongside any skill
change; a failing assertion blocks the merge.

## License

Apache 2.0 — See [LICENSE](./LICENSE) for details.
<!-- queue smoke -->
