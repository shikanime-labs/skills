# Skills

A curated catalog of self-improved agent skills for
[Hermes](https://hermes-agent.nousresearch.com/docs), Mistral Vibe,
dsh (DeepSeek Harness), and Claude Code agents.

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

### Install in Hermes

Hermes installs the skills into its own folder and scans each one first. Each
agent and profile has its own copy, so add `-p <profile>` after `hermes` for a
profile.

```bash
# One skill
hermes skills install --yes \
  shikanime-labs/skills/skills/software-development/sks-dev

# The whole catalog, from a clone of this repository
ls -d skills/*/sks-* |
  xargs -I{} hermes skills install --yes shikanime-labs/skills/{}

# Later, every outdated skill
hermes skills update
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

## Skills you start yourself

Describe the work, and the agent loads the skills it needs. You never have to
name one. These are the only ones in the slash menu of Claude Code and Mistral
Vibe, because each starts a run that you decide on; asking in plain words works
too:

| Skill | You want to |
| --- | --- |
| `sks-bonjour` | get the morning brief |
| `sks-coordinate` | run several goals from one conversation |
| `sks-iterate` | work through the board, card after card |
| `sks-bulk` | apply one instruction to many repos, issues or PRs |
| `sks-design` | design or redesign an interface |
| `sks-autopilot` | let automation open, fix and close out PRs |
| `sks-pr-artifact` | attach a report or plan to a PR |
| `sks-audit` | check the health of the fleet or an org |
| `sks-maintenance` | update dependencies and runtimes |
| `sks-continuity` | plan for outages, or test a restore |
| `sks-repo` | create a repo |
| `sks-release` | release this catalog |
| `sks-curate` | improve these skills |

Hermes has no setting to hide a skill from its commands, so it lists them all.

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

The role column says how a skill is reached. A **direct** skill starts a run you
decide on. A **transient** skill is a step that other skills load, so you need it
installed but do not start from it. A skill marked **both** loads by itself when
your request matches it, and other skills load it too. The
dependencies behind each role are in
[agent workflow](docs/agent-workflow.md#roles-and-dependencies).

### Devops

Operates a running system: release, landing, maintenance, sweeps.

| Skill | Role | Description |
| --- | --- | --- |
| `sks-continuity` | direct | Use when writing or reviewing a continuity or disaster recovery plan (PCA, PRA, BCP, DRP), setting RTO and RPO, preparing a restore test, or debriefing an outage. |
| `sks-land` | both | Use when merging or landing a target-org PR after sks-converge and review approval, or fastlaning one the user calls trivial: run the gates, merge, close the linked issue deliberately. |
| `sks-maintenance` | direct | Use when updating dependencies or runtimes, or maintaining the org's repos and fleet: Renovate and language bumps, nixpkgs upgrades, and the issue → PR → land → post-merge validation loop. |
| `sks-release` | direct | Use when cutting a release of the skills catalog: verify green main, bump manifest versions, signed tag, published notes, RC pre-release when unproven. |
| `sks-repo` | direct | Use when creating a new org repo: apply the 5-ruleset protection template, bootstrap the devlib devenv scaffold, and tag v0.1.0. |
| `sks-schedule` | both | Use when creating, editing or auditing scheduled agent jobs, or running or authoring a sweep: job naming, producer contract, idempotency keys, silent when green, who applies a finding. |
| `sks-task` | both | Use when a task, todo, timeline, kanban card, or GitHub tasklist needs a home or a runner: classify it by lifetime and audience, then route it to the surface and skill that owns it. |

### Software development

Operates on code: authoring families, the local loop, the GitHub review loop.

| Skill | Role | Description |
| --- | --- | --- |
| `sks-comment` | both | Use when reading, writing, updating, hiding or moderating comments on issues, PRs, or discussions, or locking a conversation: extraction, the directed-value bar, look-back, Hide classifiers. |
| `sks-commit` | both | Use when committing in a target-org repo: plain-English imperative titles and repo-enforced hooks such as gitlint or DCO win. |
| `sks-converge` | both | Use when a branch needs restacking, conflicts or has diverged, a PR's review threads or red checks need reconciling before landing, or a PR, check run or issue must be watched to its end state. |
| `sks-design` | direct | Use when designing or redesigning an interface — landing page, app screen, dashboard, deck, or report — with a taste anchor, a real component system, and screenshot verification. |
| `sks-dev` | both | Use when changing code in a target org's repo — a feature, fix or refactor — from its own git worktree to landing: branching, commits, push to origin, branch tracking, plain PR merge or direct push. |
| `sks-edit` | both | Use when writing code, manifests, secrets, docs, GitHub text or skills, or humanizing prose that reads as AI output: match the edited file to a topic and load its reference. |
| `sks-investigate` | both | Use when investigating a bug, test failure, build break, or unexpected behavior — find root cause, form a hypothesis, and propose a solution, never apply the fix itself. |
| `sks-issue` | both | Use when opening an RFC discussion or an issue in an org repo, or refining an issue to convergence: problem statement, command-decidable acceptance tasklist, create then triage. |
| `sks-milestone` | both | Use when provisioning, assigning or auditing GitHub milestones: milestone shape and title convention, release planes per org, drift audit, rename backfill. |
| `sks-pr` | both | Use when opening a PR in a target-org repo, taking its draft to ready for human review, or splitting a mixed commit, stack or PR into single-purpose units: push to origin, issue linkage, gates. |
| `sks-project` | both | Use when tracking issue/PR advancement on an org board: resolve the board from context or provision one, set Status to the real phase, audit drift. |
| `sks-review` | both | Use when reviewing code, a diff, a PR, or an issue — including unattended org-repo reviews: route by surface to the PR, issue, nixpkgs, NixOS-module, or catalog-skill topic. |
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
| `sks-harness` | both | Use when working in a target org's repos, operating the agent harness (Hermes, Mistral Vibe, dsh, Claude Code), or running gh as another account: ecosystem map, environment facts, identity switch. |
| `sks-doc` | both | Use when documenting a project in its in-repo docs/ and GitHub wiki, syncing both after a behavior-changing PR, or publishing a verified command or script as a reusable gist. |
| `sks-iterate` | direct | Use when running a board-driven work loop: pull the next card, apply the coordination ladder, and stop only when done or blocked, or to raise a question or a finding that may derive work. |
| `sks-plan` | both | Use when planning a milestone or a single unit from a goal, or testing the unproven belief a goal rests on: converge, decompose into ordered units, fill the milestone with boarded issues. |
| `sks-pr-artifact` | direct | Use when a Markdown or HTML report, plan, test result or visual comparison should be attached to a pull request as a PR artifact: publish, edit, view, list or delete it through `gh pr-artifact`. |
| `sks-tldr` | both | Use when closing a work loop with a status block, or when a body of work needs a durable analytical report — migration, incident, comparison, architecture decision — measured from real snapshots. |

### Autonomous AI agents

Agent orchestration and substrate.

| Skill | Role | Description |
| --- | --- | --- |
| `sks-adversarial` | both | Use when probing uncertain results in a disposable sandbox — large investigation, development, debugging, testing, UAT, white-room, or data validation before promoting a change. |
| `sks-autopilot` | direct | Use when enabling or running unattended repo automation — auto-opening PRs, auto-fixing PR checks and reviews, archiving sessions after PR merge or close — on any harness. |
| `sks-bulk` | direct | Use when applying one instruction to many targets — repos, issues, PRs, orgs, or any enumerable agentic batch: enumerate targets, drive the batch from a plan file, and verify every result. |
| `sks-coordinate` | direct | Use when coordinating several goals or days of work from one conversation: route each message, start one thread per goal with a brief and a budget, track who acts next, bring back the results. |
| `sks-curate` | direct | Use when improving, merging, compressing or resyncing skills and profiles, evolving the agent from experience, or turning a source (URL, book, code directory, notes) into a skill: evals, PR, resync. |
| `sks-gc` | both | Use when reclaiming resources leaked by agent workflows: dangling git branches, skill-created worktrees, leftover working-copy dirs, stale merged branches, and branch-cleanup cron on automata. |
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
`--force-config`. `sks-curate` installs and refreshes the profiles and the
plugins they enable. Profiles ship no cron jobs; cron ownership lives in
`sks-schedule` and operator-level Hermes cron. Credential values are blanked
in this repo — fill them in after install.

With Home Manager, import the profiles you want next to Hermes's own module:

```nix
imports = [
  inputs.hermes-agent.homeManagerModules.default
  inputs.skills.homeModules.coder
  inputs.skills.homeModules.reviewer
];
```

`homeModules` has `coder`, `designer`, `orchestrator` and `reviewer`. Each needs
`services.hermes-agent.enable` and takes the skills from the Nix store. An
activation merges the profile's settings into its `config.yaml`. A setting you
added stays, but one that the profile also sets goes back to the profile's
value, and one that a later version drops has to be removed by hand. `SOUL.md`
and the other files are replaced. Create the profile's `.env` yourself.

### Skill auto-load

Each profile's `config.yaml` and the Home Manager module list
`sks-harness`, the catalog's entry point, under `skills.auto_load`, so every
new session starts with it fully loaded in the system prompt. It routes to
the other skills, which load when the work needs them.

The `orchestrator` profile loads none, so it starts light. It takes multi-step
work from an agent that loads no catalog skill itself, runs it through the
other profiles on the board, and returns one verified result.

## Development

```bash
nix develop
```

Format Nix files before committing:

```bash
nix fmt
```

Test before committing. This runs the git hooks, the formatters with ruff, the
test suite and ty in the Nix sandbox, and CI runs the same checks:

```bash
nix flake check --accept-flake-config --no-pure-eval
```

Run one part alone while you work:

```bash
nix build --accept-flake-config --no-pure-eval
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
