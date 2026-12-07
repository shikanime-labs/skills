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

| Skill | Description |
| --- | --- |
| `sks-adversarial` | Use when probing uncertain results in a disposable sandbox — large investigation, development, debugging, testing, UAT, white-room, or data validation before promoting a change. |
| `sks-audit` | Use when auditing fleet or org health - security alerts, redteam, CI failures, alerting, Flux readiness, Kubernetes events, SDLC efficiency: read the surface, dedup, file findings, fastlane fixes. |
| `sks-audit-alertmanager` | Use when auditing active Alertmanager alerts: enumerate alertname, labels, annotations with state==active. |
| `sks-audit-ci-failures` | Use when sweeping CI failures across org repos in the trailing window: enumerate, dedup, file one issue per repo+workflow. |
| `sks-audit-cronjob-health` | Use when auditing CronJob health: stale lastScheduleTime, wedged active jobs, exhausted backoffLimit, and TooManyMissedTimes warnings. |
| `sks-audit-fleet-host-health` | Use when sweeping fleet host health: disk pressure, node conditions, and capacity per host. |
| `sks-audit-flux` | Use when auditing Flux readiness across clusters: kustomization, HelmRelease, and GitRepository sync state. |
| `sks-audit-github-security` | Use when auditing GitHub security alerts (code-scanning, secret-scanning, dependabot) across orgs: enumerate, dedup, file findings. |
| `sks-audit-kubernetes-events` | Use when harvesting Kubernetes warning events cluster-wide: record namespace, name, reason, and count per object. |
| `sks-audit-redteam` | Use when running the read-only perimeter redteam: public endpoints, Envoy routes, TLS posture, registries, and the GitHub attack surface. |
| `sks-audit-resource-efficiency` | Use when auditing resource efficiency: applicative spend versus reservations, VPA targets, per-node request arithmetic. |
| `sks-audit-sdlc-efficiency` | Use when measuring SDLC efficiency: PR cycle time, review latency, and CI queue across the org. |
| `sks-audit-security` | Use when running a source-code security audit: select attack classes, validate findings, report per class. |
| `sks-audit-workload-auth` | Use when auditing workload authentication failures: restartCount deltas checked for phrase-anchored auth markers in previous-container logs. |
| `sks-async` | Use when splitting multi-unit work into parallel, isolated jj workspaces (depth-tree fan-out) and landing as independent plain `gh pr` merges. |
| `sks-bulk` | Use when applying one instruction to many targets — repos, issues, PRs, orgs, or any enumerable agentic batch: enumerate targets, drive the batch from a plan file, and verify every result. |
| `sks-comment` | Use when reading, writing, updating, or moderating comments on issues, PRs, or discussions: cross-surface extraction, the directed-value bar, the look-back loop, and update/rectification routing. |
| `sks-commit` | Use when committing in a target-org repo: plain-English imperative titles and repo-enforced hooks (gitlint, DCO) win. |
| `sks-doc` | Use when documenting a project's technical knowledge in its in-repo docs/ and GitHub wiki: writing canonical docs/, enabling and indexing the wiki, and syncing both after a behavior-changing PR. |
| `sks-context` | Use when working in a target org's repos: the ecosystem map, environment facts, and shared assumptions every workflow skill builds on. |
| `sks-converge` | Use when a jj stack needs restacking onto moved main, or conflicts and divergent changes block the repo after a tree move — rebase, resolve each revision until pushable. |
| `sks-curate` | Use when updating, improving, compressing, or token-optimizing a skill or profile in a skills catalog: rework the body, tighten it, refresh evals, and keep it loadable. |
| `sks-delegate` | Use when isolating one unit of work in a fresh jj workspace — the mandatory entry to implementation for every unit, so concurrent WIP never folds in and bookmarks/pushes stay scoped. |
| `sks-design` | Use when designing or redesigning an interface — landing page, app screen, dashboard, deck, or report — with a taste anchor, a real component system, and screenshot verification. |
| `sks-dev` | Use when running the local dev loop in a target org's repos: branching in a fresh jj workspace, push-to-origin, jj bookmark tracking, and landing via plain gh pr merge or direct push. |
| `sks-discussion` | Use when opening an RFC Discussion in the target org as the pre-issue stage: converge on the problem, then derive the issue. |
| `sks-discussion-triage` | Use when triaging an existing org discussion: category, body shape, Q&A answer, and conversion to an issue. |
| `sks-evolve` | Use when evolving the agent substrate without a hand-named target: mine experience for signals, evolve skills, profiles, memory, conventions, cron, or config, and repeat the fitness loop. |
| `sks-edit` | Use when a write-phase change needs authoring conventions: the umbrella under `skills/software-development/` routes to the matching `sks-edit-<subject>` skill. |
| `sks-edit-github-text` | Use when writing any GitHub text in the target org's repos — commit message, issue or PR body, discussion RFC, review or issue comment. Owns shared prose rules. |
| `sks-edit-kubernetes-manifests` | Use when authoring or editing Kubernetes manifests or kustomize overlays in a GitOps repo: placement, patches, generators, labels, probes, and live-cluster cross-checks. |
| `sks-edit-nix` | Use when authoring or editing Nix in an org repo: nixfmt-sorted style, single-use let bindings, no explanatory comments, YAGNI on new options. |
| `sks-edit-skill` | Use when creating a brand-new skill or profile for a skills catalog: grounded body, evals, manifests, and ship through the dev workflow. |
| `sks-edit-sops-secrets` | Use when editing sops-encrypted files: decrypt-and-edit workflow, re-encryption guards, and sops-nix secret plumbing. |
| `sks-edit-text` | Use when writing or revising technical English — docs, runbooks, commits, PR and issue bodies, error messages — under ASD-STE100 Simplified Technical English rules. |
| `sks-edit-ts` | Use when writing or reviewing TypeScript: parse-don't-validate boundaries, cast-free explicit types, linear single-purpose functions, and schema-first inputs. |
| `sks-gc` | Use when reclaiming resources leaked by agent workflows: dangling jj bookmarks, skill-created workspaces, leftover working-copy dirs, and stale merged branches on GitHub remotes. |
| `sks-gist` | Use when a verified command, script, config, or output would be retyped or re-derived later — publish it as a gist for DRY reuse and link it from the artifact that motivated it. |
| `sks-hypothesis` | Use when a goal rests on an unproven belief before any planning: state the hypothesis, run the experiment, record the verdict, and hand only confirmed outcomes to sks-plan. |
| `sks-investigate` | Use when investigating a bug, test failure, build break, or unexpected behavior — find root cause, form a hypothesis, and propose a solution, never apply the fix itself. |
| `sks-issue` | Use when opening an issue in an org repo: body is the problem statement, acceptance criteria as a command-decidable tasklist. |
| `sks-issue-refine` | Use when iterating a problem to convergence inside its GitHub issue via research and comments before deriving the PR. |
| `sks-issue-triage` | Use when triaging an existing org issue: assign type, labels, assignee, milestone, project, relationships, and fields; close with rationale if not workable. |
| `sks-land` | Use when landing a target-org PR after reconciliation (sks-pr-resolve) and review approval gates pass; closes the linked issue deliberately. |
| `sks-maintenance` | Use when maintaining the org's repos, fleet, and runtimes: renovate and language dependency bumps, nixpkgs/runtime upgrades, and the issue → PR → land → post-merge validation loop. |
| `sks-fastlane` | Use when the user designates a change as trivial and asks for an expedited merge: run the eligibility gate, then merge once CI is green. |
| `sks-humanize` | Use when prose reads as AI output — strip the tells and restore a human voice in release notes, blog posts, docs intros, and summaries. |
| `sks-milestone` | Use when provisioning, assigning or auditing GitHub milestones: milestone shape and title convention, release planes per org, drift audit, rename backfill. |
| `sks-plan` | Use when planning a milestone from a goal or a single unit: converge direction, decompose into dependency-ordered units, fill the milestone with triaged, boarded issues ready for sks-iterate. |
| `sks-moderate` | Use when hiding, unhiding, or moderating comments on GitHub issues, PRs, or discussions, or locking and unlocking conversations: Hide-feature classifiers and GraphQL mutations, REST conversation locks, verification. |
| `sks-triage-notification` | Use when sweeping unread GitHub notifications: filter noise, act on the answerable, mark processed threads read, never re-report a thread. |
| `sks-pr` | Use when opening a PR in a target-org repo: push to origin, --head org:branch, plain-English title, issue linkage, parity with commit. |
| `sks-pr-ready` | Use when switching an org PR from draft to ready for human review: verify CI green on the pushed head, first review done, triage complete, body reconciled with the diff, then gh pr ready. |
| `sks-pr-resolve` | Use when resolving a PR's review conversations, including CodeRabbit review comments, checking the DoD ledger, and reconciling before merge (no merge itself). |
| `sks-pr-triage` | Use when triaging an existing org PR: labels, assignee, milestone, and reviewers. |
| `sks-project` | Use when tracking issue/PR advancement on an org board: resolve the board from context or provision one, set Status to the real phase, audit drift. |
| `sks-release` | Use when cutting a release of the skills catalog: verify green main, bump manifest versions, signed tag, published notes, RC pre-release when unproven. |
| `sks-tldr` | Use when ending any agent work loop — investigation, dev unit, batch, or delegation fan-out: emit the fixed report block so status, evidence, and handoff stay uniform across parallel tasks. |
| `sks-split` | Use when one jj commit or in-flight stack has grown multiple responsibilities and must be split into parallel sibling units or a parent/child stack, decided per unit pair by dependency. |
| `sks-iterate` | Use when running a board-driven work loop across cards: pull the next card, apply the coordination ladder per card, stop on empty column, BLOCKED parking, or budget exhaustion. |
| `sks-sudo` | Use when a gh operation must run under a different org identity: lock, switch to the agent account, confirm the flip, restore the operator. |
| `sks-swarm` | Use when distributing a task across a cluster of agents over A2A — route by capability need, machine resource, and runner pressure, optionally in a disposable sks-adversarial sandbox. |
| `sks-repo` | Use when creating a new org repo: apply the 5-ruleset protection template, bootstrap the devlib devenv scaffold, and tag v0.1.0. |
| `sks-triage` | Use when triaging a target org, repo, issue, or PR: sweep the scope for untriaged items, then assign every empty, context-derivable field — type, labels, assignee, fields. |
| `sks-review` | Use when reviewing code, a diff, or a PR — including unattended org-repo reviews: core PR pass here; surface slices for nixpkgs, NixOS modules, and catalog skills. |
| `sks-review-nixpkgs` | Use when reviewing an upstream NixOS/nixpkgs PR: build every changed package with nixpkgs-review and check the diff against nixpkgs conventions. |
| `sks-review-nixos-modules` | Use when reviewing a NixOS-module repo PR (knix, machines, manifests class): file-relative path literals, stub-module claims, sops recipients. |
| `sks-review-skills` | Use when a diff touches catalog or repo-local skills: verify conformance to sks-edit-skill anatomy and to every applicable sks-edit-* skill for the instruction text. |
| `sks-selfupdate` | Use when the whole skills catalog needs the curate, land, and resync pass: audit every skill, curate the defects, ship one PR, resync local Hermes agents. |
| `hermes-agent-overrides` | Runtime fixes for Hermes Agent on the automata fleet host. |

### Agent profiles

`profiles/<name>/` carries one Hermes profile distribution per directory
(`distribution.yaml`, `SOUL.md`, `config.yaml`, `cron/`) — the shikanime
fleet's agent personas, versioned like the skills above. Install with:

```bash
hermes profile install --name <name> --force profiles/<name>
```

Each install registers the profile with `hermes profile update` semantics:
persona, settings, and cron are distribution-owned; memories, sessions, and
credentials are never touched. Credential values are blanked in this repo —
fill them in after install.

## Development

```bash
nix develop
```

Format Nix files before committing:

```bash
nix fmt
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
