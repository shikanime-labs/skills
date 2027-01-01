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

- `role: direct` — a user or a schedule starts it. No skill depends on it. It
  is the only role in the slash menu.
- `role: transient` — other skills load it as a step. It is not a starting
  point, but it must be installed for the skills that use it.
- `role: both` — it loads by itself when a request matches its description, and
  other skills load it too.
- `depends_on` — the skills this one loads, or hands work to, to finish its
  own run. A skill it only routes away to, or names as the next stage, is not
  a dependency; that belongs in See also.

Every skill loads by itself, direct ones included: the user describes the work
and never has to name a skill. `transient` and `both` skills set
`user-invocable: false`, which takes them out of the menu in Claude Code and
Mistral Vibe and changes nothing for the model. Hermes ignores that key and lists
every skill as a command. Never set `disable-model-invocation: true`: it stops
automatic loading in Claude Code.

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

Read the table from the top. Layer 0 loads nothing, and every other skill loads
only from lower layers. When you change a skill, check the skills in its Used by
column.

Before adding a skill, look for the one that already owns the step. A step that
one skill owns, or that its users would load along with that skill, is a file in
its `references/` with a line under When to Use, not a new skill: every
description is in context in every session.

`related_skills` keeps its wider meaning: every dependency plus the neighbours
worth knowing. The table is generated; after a change to a role or a
dependency, replace it with the output of:

```bash
cd skills/autonomous-ai-agents/sks-curate
python3 scripts/catalog-audit.py --roles ../../..
```

| Layer | Skill | Role | Depends on | Used by |
| --- | --- | --- | --- | --- |
| 0 | `sks-design` | direct | none | none |
| 0 | `sks-doc` | both | none | `sks-audit`, `sks-autopilot`, `sks-bonjour`, `sks-continuity`, `sks-coordinate`, `sks-curate`, `sks-dev`, `sks-gc`, `sks-investigate`, `sks-iterate`, `sks-maintenance`, `sks-plan`, `sks-triage` |
| 0 | `sks-edit` | both | none | `sks-audit`, `sks-bonjour`, `sks-comment`, `sks-commit`, `sks-curate`, `sks-dev`, `sks-issue`, `sks-maintenance`, `sks-pr`, `sks-release`, `sks-review`, `sks-tldr`, `sks-triage` |
| 0 | `sks-harness` | both | none | every skill |
| 0 | `sks-pr-artifact` | direct | none | none |
| 0 | `sks-task` | both | none | every skill |
| 1 | `sks-commit` | both | `sks-edit` | `sks-bulk`, `sks-dev`, `sks-land`, `sks-maintenance`, `sks-pr`, `sks-release` |
| 1 | `sks-investigate` | both | `sks-doc`, `sks-task` | `sks-adversarial`, `sks-converge`, `sks-iterate` |
| 1 | `sks-review` | both | `sks-edit` | `sks-autopilot`, `sks-comment`, `sks-curate`, `sks-dev`, `sks-maintenance`, `sks-pr` |
| 1 | `sks-tldr` | both | `sks-edit` | `sks-bonjour`, `sks-plan`, `sks-project` |
| 1 | `sks-triage` | both | `sks-doc`, `sks-edit` | `sks-audit`, `sks-bonjour`, `sks-dev`, `sks-issue`, `sks-land`, `sks-maintenance`, `sks-milestone`, `sks-plan`, `sks-pr` |
| 2 | `sks-comment` | both | `sks-edit`, `sks-review` | `sks-dev`, `sks-issue`, `sks-iterate`, `sks-land`, `sks-plan` |
| 2 | `sks-milestone` | both | `sks-task`, `sks-triage` | `sks-iterate`, `sks-plan`, `sks-release` |
| 2 | `sks-project` | both | `sks-task`, `sks-tldr` | `sks-curate`, `sks-dev`, `sks-iterate`, `sks-land`, `sks-maintenance`, `sks-plan`, `sks-repo`, `sks-schedule` |
| 3 | `sks-issue` | both | `sks-comment`, `sks-edit`, `sks-task`, `sks-triage` | `sks-audit`, `sks-bonjour`, `sks-continuity`, `sks-curate`, `sks-dev`, `sks-iterate`, `sks-land`, `sks-maintenance`, `sks-plan`, `sks-pr` |
| 3 | `sks-repo` | direct | `sks-project` | none |
| 3 | `sks-schedule` | both | `sks-project`, `sks-task` | `sks-audit`, `sks-autopilot`, `sks-gc` |
| 4 | `sks-bonjour` | direct | `sks-doc`, `sks-edit`, `sks-issue`, `sks-tldr`, `sks-triage` | none |
| 4 | `sks-continuity` | direct | `sks-doc`, `sks-issue` | none |
| 4 | `sks-gc` | both | `sks-doc`, `sks-schedule` | `sks-adversarial`, `sks-autopilot`, `sks-converge`, `sks-dev`, `sks-swarm` |
| 5 | `sks-adversarial` | both | `sks-gc`, `sks-investigate`, `sks-task` | `sks-audit`, `sks-plan`, `sks-swarm` |
| 5 | `sks-converge` | both | `sks-gc`, `sks-investigate` | `sks-autopilot`, `sks-land`, `sks-pr` |
| 6 | `sks-land` | both | `sks-comment`, `sks-commit`, `sks-converge`, `sks-harness`, `sks-issue`, `sks-project`, `sks-task`, `sks-triage` | `sks-audit`, `sks-bulk`, `sks-curate`, `sks-dev`, `sks-iterate`, `sks-maintenance`, `sks-release` |
| 6 | `sks-plan` | both | `sks-adversarial`, `sks-comment`, `sks-doc`, `sks-issue`, `sks-milestone`, `sks-project`, `sks-task`, `sks-tldr`, `sks-triage` | `sks-dev`, `sks-iterate`, `sks-maintenance` |
| 6 | `sks-pr` | both | `sks-commit`, `sks-converge`, `sks-edit`, `sks-harness`, `sks-issue`, `sks-review`, `sks-task`, `sks-triage` | `sks-autopilot`, `sks-bulk`, `sks-curate`, `sks-dev`, `sks-maintenance` |
| 6 | `sks-swarm` | both | `sks-adversarial`, `sks-gc`, `sks-task` | `sks-curate` |
| 7 | `sks-audit` | direct | `sks-adversarial`, `sks-doc`, `sks-edit`, `sks-issue`, `sks-land`, `sks-schedule`, `sks-task`, `sks-triage` | none |
| 7 | `sks-autopilot` | direct | `sks-converge`, `sks-doc`, `sks-gc`, `sks-pr`, `sks-review`, `sks-schedule` | none |
| 7 | `sks-bulk` | direct | `sks-commit`, `sks-land`, `sks-pr`, `sks-task` | none |
| 7 | `sks-dev` | both | `sks-comment`, `sks-commit`, `sks-doc`, `sks-edit`, `sks-gc`, `sks-issue`, `sks-land`, `sks-plan`, `sks-pr`, `sks-project`, `sks-review`, `sks-task`, `sks-triage` | `sks-coordinate`, `sks-curate`, `sks-iterate` |
| 7 | `sks-maintenance` | direct | `sks-commit`, `sks-doc`, `sks-edit`, `sks-issue`, `sks-land`, `sks-plan`, `sks-pr`, `sks-project`, `sks-review`, `sks-triage` | none |
| 7 | `sks-release` | direct | `sks-commit`, `sks-edit`, `sks-land`, `sks-milestone` | none |
| 8 | `sks-coordinate` | direct | `sks-dev`, `sks-doc`, `sks-task` | none |
| 8 | `sks-curate` | direct | `sks-dev`, `sks-doc`, `sks-edit`, `sks-issue`, `sks-land`, `sks-pr`, `sks-project`, `sks-review`, `sks-swarm`, `sks-task` | none |
| 8 | `sks-iterate` | direct | `sks-comment`, `sks-dev`, `sks-doc`, `sks-investigate`, `sks-issue`, `sks-land`, `sks-milestone`, `sks-plan`, `sks-project`, `sks-task` | none |

## Family map

Start from the row that matches the task, load one skill, then follow its own
pointers. Descriptions live in `README.md` and in each skill's frontmatter.

| The task | Start from |
| --- | --- |
| Route work, or settle which skill applies | `sks-harness`, `sks-task` |
| Several goals, or a board to work through | `sks-coordinate`, `sks-iterate` |
| Settle a problem or a direction | `sks-issue`, `sks-plan`, `sks-design` |
| Triage and track | `sks-triage`, `sks-project`, `sks-milestone` |
| Change code | `sks-dev`, which loads `sks-edit`, `sks-commit` |
| Find a cause, or try something safely | `sks-investigate`, `sks-adversarial` |
| Open, review, reconcile and land a PR | `sks-pr`, `sks-review`, `sks-converge`, `sks-land` |
| Attach a report to a PR | `sks-pr-artifact` |
| Many targets, or many machines | `sks-bulk`, `sks-swarm` |
| Run without a prompt | `sks-schedule`, `sks-autopilot` |
| Keep the fleet healthy | `sks-audit`, `sks-maintenance`, `sks-gc` |
| Create a repo or cut a release | `sks-repo`, `sks-release` |
| Write, comment or report | `sks-doc`, `sks-comment`, `sks-tldr`, `sks-bonjour` |
| Improve this catalog | `sks-curate` |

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

`sks-harness` owns the ladder: take the smallest rung that fits, from this
session up to `sks-swarm`, and give every agent a budget and an artifact to
return. Every rung keeps one execution ledger, and the parent verifies child
evidence.

## Time-to-prod and reliability metrics

Read `sks-audit` for delivery metrics and `sks-maintenance` for incident and
recovery timing. Track time-to-prod, the MTTR family, SLI/SLO, and error budget
only when service-specific sources exist; never infer values from PR latency or
watch timeouts.

## See also

- `docs/authoring-practices.md` — the rules for authoring and compressing these
skills.
- `sks-harness` — the shared doctrine and the environment probes.
