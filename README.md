# Skills

A curated catalog of self-improved agent skills for
[Hermes](https://hermes-agent.nousresearch.com/docs), Mistral Vibe,
AutoClaw, dsh (DeepSeek Harness), and Claude Code agents.

This catalog encodes **one org-agnostic workflow** distilled from practice,
covering the full lifecycle: **discussion → issue → issue comments → PR**,
with proven-done gates, assumption validation, worktree parallel fan-out,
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

### Install for dsh (DeepSeek Harness)

Copy the skill directories into the dsh skills paths, or point an existing
clone at them — the routes and the verify step are in `sks-harness`'s
`references/dsh.md`:

```bash
# Copy every skill into a user-global skills directory
for d in skills/*/*/; do cp -R "$d" ~/.dsh/skills/; done
for d in skills/*/*/; do cp -R "$d" ~/.agents/skills/; done
```

Verify the load: the skill resolves through the harness `skill` tool by
exact name in a fresh session, with the frontmatter `name` equal to the
directory.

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
are org-neutral; organization-specific conventions load on demand. Each org has
one common rules file, in `sks-harness`:

- `references/shikanime.md` — shikanime defaults (plain-English
  commits, Automata co-author trailer, plain `gh pr` landing).
- `references/cloud-pi-native.md` — cloud-pi-native overrides (French
  artifacts, conventional commits, Release Please, console specifics).

A skill ships a file of the same name only for what is specific to it.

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
5. **Parallelize in a graph** — `sks-task` fan-out splits multi-unit work
   into git worktrees (fan-out), joins with multi-parent commits, lands as
   independent PRs or stacked chains.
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

The role column says how a skill is meant to be reached. A **direct** skill is
one you ask for. A **transient** skill is loaded by other skills as a step, so
you need it installed but do not start from it. **Both** covers the rest. The
dependencies behind each role are in
[agent workflow](docs/agent-workflow.md#roles-and-dependencies).

### Devops

Operates a running system: release, landing, maintenance, sweeps.

| Skill | Role | Description |
| --- | --- | --- |
| `sks-land` | both | Use when landing a target-org PR after reconciliation by sks-converge and review approval gates pass; closes the linked issue deliberately. |
| `sks-maintenance` | direct | Use when maintaining the org's repos, fleet, and runtimes: renovate and language dependency bumps, nixpkgs/runtime upgrades, and the issue → PR → land → post-merge validation loop. |
| `sks-release` | direct | Use when cutting a release of the skills catalog: verify green main, bump manifest versions, signed tag, published notes, RC pre-release when unproven. |
| `sks-repo` | direct | Use when creating a new org repo: apply the 5-ruleset protection template, bootstrap the devlib devenv scaffold, and tag v0.1.0. |
| `sks-schedule` | both | Use when creating, editing, or auditing scheduled agent jobs — cron for the agent, Hermes cron: job naming, prompt shape, producer contract, toolsets, continuity, idempotency keys, one-shot cleanup. |
| `sks-sweep` | both | Use when running or authoring a sweep — cron fleet audits, repo hygiene, notification scans: the silent-when-green contract, two-pass applies, and the traps that silently zero a sweep. |
| `sks-task` | both | Use when a task, todo, timeline, kanban card, or GitHub tasklist needs a home or a runner: classify it by lifetime and audience, then route it to the surface and skill that owns it. |
| `sks-watch` | both | Use when a PR, check run, or issue must be watched to a terminal state before the next act: one bounded script per watch, one line per state change, distinct exits for success, failure, and timeout. |

### Software development

Operates on code: authoring families, the local loop, the GitHub review loop.

| Skill | Role | Description |
| --- | --- | --- |
| `sks-comment` | both | Use when reading, writing, updating, or moderating comments on issues, PRs, or discussions: cross-surface extraction, the directed-value bar, the look-back loop, and update/rectification routing. |
| `sks-commit` | both | Use when committing in a target-org repo: plain-English imperative titles and repo-enforced hooks such as gitlint or DCO win. |
| `sks-converge` | both | Use when a branch needs restacking onto moved origin/main, hits merge conflicts or has diverged, or a PR's review threads, DoD ledger, and red required checks need reconciling before landing. |
| `sks-design` | direct | Use when designing or redesigning an interface — landing page, app screen, dashboard, deck, or report — with a taste anchor, a real component system, and screenshot verification. |
| `sks-dev` | both | Use when running the local dev loop in a target org's repos: branching in a fresh git worktree, push-to-origin, branch tracking, and landing via a plain PR merge or direct push. |
| `sks-discussion` | both | Use when opening an RFC Discussion in the target org as the pre-issue stage: converge on the problem, then derive the issue. |
| `sks-edit` | transient | Use when a write-phase change needs authoring conventions: match edited files to a topic in the index and load its reference (TypeScript, Nix, secrets, manifests, prose, GitHub text, skills). |
| `sks-fastlane` | both | Use when the user designates a change as trivial and asks for an expedited merge: run the eligibility gate — risk label first — then merge once CI is green. |
| `sks-humanize` | both | Use when prose reads as AI output — strip the tells and restore a human voice. |
| `sks-hypothesis` | both | Use when a goal rests on an unproven belief before any planning: state the hypothesis, run the experiment, record the verdict, and hand only confirmed outcomes to sks-plan. |
| `sks-investigate` | both | Use when investigating a bug, test failure, build break, or unexpected behavior — find root cause, form a hypothesis, and propose a solution, never apply the fix itself. |
| `sks-issue` | both | Use when opening an issue in an org repo: body is the problem statement, acceptance criteria as a command-decidable tasklist; owns the create → triage order. |
| `sks-issue-refine` | both | Use when iterating a problem to convergence inside its GitHub issue via research and comments before deriving the PR. |
| `sks-learn` | direct | Use when the user asks to learn, absorb, or turn a source — a doc URL, a code directory, a book, a spec, pasted notes — into a reusable skill: one tight body or a knowledge-base layout. |
| `sks-milestone` | both | Use when provisioning, assigning or auditing GitHub milestones: milestone shape and title convention, release planes per org, drift audit, rename backfill. |
| `sks-moderate` | both | Use when hiding, unhiding, or moderating comments on GitHub issues, PRs, or discussions, or locking conversations: Hide-feature classifiers, GraphQL mutations, REST locks, verification. |
| `sks-pr` | both | Use when opening a PR in a target-org repo: push to origin, bare --head, plain-English title, issue linkage, isolation gate, opens as a draft. |
| `sks-pr-ready` | both | Use when switching an org PR from draft to ready for human review: verify CI green on the pushed head, first review done, triage complete, body reconciled with the diff, then mark the PR ready. |
| `sks-project` | both | Use when tracking issue/PR advancement on an org board: resolve the board from context or provision one, set Status to the real phase, audit drift. |
| `sks-review` | both | Use when reviewing code, a diff, a PR, or an issue — including unattended org-repo reviews: route by surface to the PR, issue, nixpkgs, NixOS-module, or catalog-skill topic. |
| `sks-split` | direct | Use when one commit or in-flight stack has grown multiple responsibilities and must be split into parallel sibling units or a parent/child stack, per unit pair by dependency. |
| `sks-triage` | both | Use when triaging org issues, PRs, discussions, or notification queues: sweep a repo or org, assign empty context-derivable fields, close unworkable items, requalify when evidence moved. |

### Security

Audit surfaces around the sks-audit umbrella.

| Skill | Role | Description |
| --- | --- | --- |
| `sks-audit` | direct | Use when auditing fleet or org health: security alerts, redteam, CI failures, alerting, Flux readiness, k8s events, SDLC efficiency, source-code audits — dedup, file findings, fastlane fixes. |

### Productivity

Operates on information about work: planning, reporting, context.

| Skill | Role | Description |
| --- | --- | --- |
| `sks-bonjour` | direct | Use when the operator asks for the morning brief or the day's opening state: collect overnight signals, classify, present the decision brief, route actions. |
| `sks-harness` | both | Use when working in a target org's repos or operating the agent harness (Hermes, Mistral Vibe, AutoClaw, dsh, or Claude Code): the ecosystem map, environment facts, and harness references. |
| `sks-doc` | both | Use when documenting a project's technical knowledge in its in-repo docs/ and GitHub wiki: writing canonical docs/, enabling and indexing the wiki, and syncing both after a behavior-changing PR. |
| `sks-gist` | direct | Use when a verified command, script, config, or output would be retyped or re-derived later — publish it as a gist for DRY reuse and link it from the artifact that motivated it. |
| `sks-iterate` | direct | Use when running a board-driven work loop: pull the next card, apply the coordination ladder, and stop only when done or blocked, or to raise a question or a finding that may derive work. |
| `sks-plan` | both | Use when planning a milestone from a goal or a single unit: converge direction, decompose into dependency-ordered units, fill the milestone with triaged, boarded issues ready for sks-iterate. |
| `sks-tldr` | both | Use when closing a work loop with a status block, or when a body of work needs a durable analytical report — migration, incident, comparison, architecture decision — measured from real snapshots. |

### Autonomous AI agents

Agent orchestration and substrate.

| Skill | Role | Description |
| --- | --- | --- |
| `sks-adversarial` | both | Use when probing uncertain results in a disposable sandbox — large investigation, development, debugging, testing, UAT, white-room, or data validation before promoting a change. |
| `sks-autopilot` | direct | Use when enabling or running unattended repo automation — auto-opening PRs, auto-fixing PR checks and reviews, archiving sessions after PR merge or close — on any harness. |
| `sks-bulk` | both | Use when applying one instruction to many targets — repos, issues, PRs, orgs, or any enumerable agentic batch: enumerate targets, drive the batch from a plan file, and verify every result. |
| `sks-curate` | both | Use when updating, improving, compressing, or token-optimizing a skill or profile in a skills catalog: rework the body, tighten it, refresh evals, and keep it loadable. |
| `sks-delegate` | transient | Use when isolating one unit of work in a fresh git worktree — the mandatory entry to implementation for every unit, so concurrent WIP never folds in and branches/pushes stay scoped. |
| `sks-evolve` | direct | Use when evolving the agent substrate without a hand-named target: mine experience for signals, evolve skills, profiles, memory, conventions, cron, or config, and repeat the fitness loop. |
| `sks-gc` | both | Use when reclaiming resources leaked by agent workflows: dangling git branches, skill-created worktrees, leftover working-copy dirs, stale merged branches, and branch-cleanup cron on automata. |
| `sks-selfupdate` | both | Use when the whole skills catalog needs the curate, land, and resync pass: audit every skill, curate the defects, ship one PR, resync local Hermes agents. |
| `sks-sudo` | transient | Use when a gh operation must run under a different org identity: lock, switch to the agent account, confirm the flip, restore the operator. |
| `sks-swarm` | both | Use when distributing a task across a cluster of agents over A2A — route by capability need, machine resource, and runner pressure, optionally in a disposable sks-adversarial sandbox. |

### Agent profiles

`profiles/<name>/` carries one Hermes profile distribution per directory
(`distribution.yaml`, `SOUL.md`, `config.yaml`) — the shikanime fleet's
agent personas, versioned like the skills above. Install with:

```bash
hermes profile install --name <name> --force ~/skills/profiles/<name>
```

Each install registers the profile with `hermes profile update` semantics:
persona and settings are distribution-owned; memories, sessions, and
credentials are never touched. An update replaces `config.yaml` only with
`--force-config`. `sks-selfupdate` installs and refreshes the profiles and the
plugins they enable. Profiles ship no cron jobs; cron ownership lives in
`sks-schedule` and operator-level Hermes cron. Credential values are blanked
in this repo — fill them in after install.

### Skill auto-load

Each profile's `config.yaml` and the Home Manager module list
`sks-harness`, the catalog's entry point, under `skills.auto_load`, so every
new session starts with it fully loaded in the system prompt. It routes to
the other skills, which load when the work needs them.

## Development

```bash
nix develop
```

Format Nix files before committing:

```bash
nix fmt
```

Test before committing. This runs the git hooks, the test suite and the locked
ruff, and CI runs the same command:

```bash
devenv test
```

Run one part alone while you work:

```bash
uv run --locked pytest
uv run --locked ruff check .
uv run --locked ty check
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
