# Skill authoring practices

The agentskills.io best-practices distillation for catalog skills.
Read this before authoring or materially editing any SKILL.md.

## What a skill is for

A skill is the glue between what a harness does not do and what a model wrongly
assumes. This catalog holds workflows that are the same in every repository. A
rule that is true in one repository goes in that repository's `.agents/skills/`.
Put every other rule through these questions, in order, and stop at the first
yes:

1. **Can a harness setting or a GitHub rule do it?** Turn that on, and take the
   rule out. Ask for each harness in use, because the answer differs.
2. **Would the model get it wrong alone, or is it our own convention?** It goes
   in the skill body, written once, in the skill that owns the step.
3. **Is it missing from one harness only?** It goes in the reference file for
   that harness, with a line in `docs/harness-gaps.md`. Delete both when the
   harness catches up.
4. **None of these?** Delete it. Known advice, repeats of another skill and
   sections kept for symmetry cost tokens in every run.

## Skill Authoring Practices

Source: agentskills.io best practices (`skill-creation/best-practices`,
`optimizing-descriptions`, `evaluating-skills`) and the `skill-creator` skill.

- **Ground in real execution.** Extract the skill from a hands-on task, not a
  template: the steps that worked, the corrections made, the input/output
  formats, the context the agent lacked. Synthesize from project artifacts
  (runbooks, review comments, patches) — never from generic references.
- **Spend context wisely.** Add what the agent lacks (project conventions,
  non-obvious edge cases, exact APIs); omit what it already knows. Aim for
  moderate detail — concise stepwise guidance beats exhaustive coverage.
  When a skill needs delegation, spawning, or multi-agent coordination, point
  at the `hermes-agent` skill (its spawning-additional-hermes-instances
  section) instead of restating `delegate_task` call shapes or spawn commands.
  See
  <https://hermes-agent.nousresearch.com/docs/user-guide/skills/bundled/autonomous-ai-agents/autonomous-ai-agents-hermes-agent#spawning-additional-hermes-instances>.
- **Defaults, not menus.** Pick one default tool/approach per decision; mention
  alternatives only as an escape hatch.
- **Procedures over declarations.** Teach how to approach a class of problems,
  not the answer to one instance. Output-format templates, constraints, and tool
  specifics are still fine.
- **Progressive disclosure.** Keep `SKILL.md` under 500 lines / ~5,000 tokens.
  Push detailed reference into `references/` with an explicit load condition
  ("read `references/<topic>.md` when the API returns a non-200"), never a
  generic "see references/".
- **Calibrate control.** Prescribe exact sequences for fragile or
  consistency-critical operations; explain _why_ and leave freedom where
  multiple approaches are valid.
- **Pitfalls > general advice.** A `## Pitfalls` section of concrete
  corrections that defy assumptions is the highest-value content. When an
  agent makes a mistake you correct, add the correction there. The heading is
  always `## Pitfalls`; `## Gotchas` is never used.
- **Templates + checklists.** Give output templates for fixed formats; use
  checklists for multi-step workflows; add validation loops
  (do → check → fix →
  repeat) and plan-validate-execute for batch or destructive operations.
- **Descriptions drive triggering.** Imperative, intent-focused, "pushy": list
  contexts where the skill applies, even when the user doesn't name the domain.
  Keep the `Use when` / `À utiliser quand` trigger and the 200-char cap (the
  spec allows 1024). Put the words a user would say in the first 57 characters:
  Hermes cuts each description to 60 in its skill index unless
  `skills.index_desc_limit` raises it.
- **Evaluate, then iterate.** Ship `evals/evals.json` with 2-3 realistic prompts
  (varied phrasing, one edge case) and objective assertions graded with evidence
  — not "output is good", not exact-phrase brittleness. The agent run
  is optional and the maintainer decides; the PR says whether one ran. When it
  runs, compare with-skill to baseline, review with a human, fix, rerun. Stop
  when feedback is empty or improvement plateaus. `skill-creator` automates the
  loop (run → grade → benchmark → eval-viewer).

## Categorization

`skills/` mirrors the Hermes built-in categories. File a skill by what it
operates on, never by what it touches — a skill that drives `gh` is not a
devops skill for that reason alone.

| Operates on | Category | Test |
|---|---|---|
| a running system | `devops` | ships, cuts, or maintains something in production |
| code | `software-development` | the artifact is repo content: authoring, review loop, branch surgery |
| information about work | `productivity` | the artifact is a plan, report, index, or doc about the work |
| audit surfaces | `security` | the output is a finding on a system's posture |
| agent orchestration | `autonomous-ai-agents` | fans out to, or evolves, other agents |

The GitHub review loop (issue, PR, comment, discussion, triage and its
notification sweep) is `software-development`: Hermes files its own `github`
skill there.

Tie-breakers:

- Two candidates fit → name the artifact the skill leaves behind and file
  under that row. Still tied → file where Hermes files its nearest builtin.
- A family is one skill with a topic file per subject (`sks-edit`
  `references/<subject>.md`), never one skill per subject.
- Never add a category to dodge a tie: five rows cover every catalog skill.

Register the path in both `skills.json` and `package.json` in the same
commit. A move is a directory rename plus both registry rows; no body,
eval, or reference changes ride along.

## Roles and dependencies

Declare both in the frontmatter, under `metadata.catalog`. Definitions and the
generated table: `docs/agent-workflow.md`, Roles and dependencies.

- Pick `role` by who starts the skill: `direct` (a user or a schedule),
  `transient` (another skill's step), or `both`. Set `user-invocable: false`
  on every skill that is not `direct`; the audit checks it.
- List in `depends_on` only what the skill's own steps load or hand work to.
  Name each one in the body at the step that needs it, and in
  `related_skills`.
- `scripts/catalog-audit.py` in `sks-curate` fails a role that contradicts
  the catalog: a direct skill something depends on, or a transient one
  nothing does. It also fails a dependency loop, and a step that loads another
  skill's file without declaring that skill. How to break a loop is in
  `docs/agent-workflow.md`.

## Tier costs and loading levels

Content loads in three levels with distinct token costs. Design around them,
not around topics:

| Level | Content | When loaded | Cost |
|---|---|---|---|
| 1 | name and description | Always, at startup | ~chars/4 + 25 tokens |
| 2 | SKILL.md body | When the skill triggers | Keep under ~5k tokens |
| 3 | references/, scripts/ | On demand while executing | What is read |

A skill's bundled context is effectively unbounded — the agent reads files on
demand — so level-3 size is not a constraint; level-1 and level-2 discipline
is.

## Single file versus references/

Default to a single SKILL.md. Split into `references/` only when BOTH hold:

1. **Conditional loading** — a meaningful chunk serves only a subset of
   invocations (e.g. a forms guide most PDF tasks never touch). If every
   invocation reads everything, splitting adds Read round-trips and saves
   nothing.
2. **Size pressure** — the body exceeds budget (recommended 25k chars, hard
   ceiling 50k; measure with `wc -c`, chars track tokens at ~4/char — line
   counts are not a metric).
3. **Implementation layer** — forge and harness specifics (the commands,
   API shapes, and store paths of GitHub, GitLab, Gitea, Forgejo, Hermes,
   dsh, and friends) live in `references/`, one file per surface —
   `references/github.md` for GitHub mechanics, split by subtopic as
   `github-<subtopic>.md` once one outgrows ~100 lines; the GitHub
   surface always carries the `github` prefix, never `gh-*` — regardless
   of size. The body stays at the instruction layer: the
   procedure and its gates, routing one hop to the detail. This holds
   even when both conditions above say single-file.

**Distribution is a veto.** A skill that must travel as one file (CLI-embedded,
printed by a subcommand, shared by paste) stays single-file regardless of size
— condense instead. Condensing cuts redundancy while preserving every
load-bearing instruction; losing substance to hit a line count is the failure
mode, not the fix.

## Reference hygiene

- References one level deep from SKILL.md — depth is the reference CHAIN
  (a.md → b.md → c.md), not directory nesting. Partial reads miss content in
  deep chains.
- Over ~100 lines, a reference gets a table of contents at the top.
- Split large references by subtopic so each task pulls only what it needs; a
  single many-hundred-line reference defeats progressive disclosure.
- Code can be executable tool or reference documentation — state explicitly
  whether a script is run or read.

## Testing descriptions

The description is the routing surface; the body cannot help if the trigger
fails. Test with:

- 8-10 realistic should-trigger prompts (casual phrasing, typos, file paths).
- 8-10 near misses that should NOT trigger, including adjacent skills the
  description might steal from.
- Skills under-trigger more often than they over-trigger — be assertive in
  the description for true positives.

## Workflow shapes

Name the shape explicitly in the body rather than assuming the agent infers
it: sequential (numbered steps with exact commands), decision tree (route on
task type up front), feedback loop (validate → fix → re-validate, exits only
on pass), checklist (long tasks copy and tick items).

## Degrees of freedom

Match instruction rigidity to task fragility: text guidelines when several
good approaches exist; pseudocode/templates when a stable pattern holds;
exact scripts and schemas when correctness depends on exact values. Hard
MUST constraints only near real cliffs — security, irreversible writes,
schema field names, data loss.

## Anti-patterns

- Description as narrative ("this skill helps with X") instead of a routing
  rule ("use when the user asks for X").
- All content inline — reference material stuffed into SKILL.md taxes every
  invocation.
- Blurred categories — disparate domains combined in one skill.
- Anticipatory authoring — writing skills for hypothetical needs instead of
  extracting from successful runs.
- Rigidity where judgment works — locking the agent into strict rules where
  context should decide.
- README.md inside a skill folder — confuses loaders; SKILL.md is the only
  entry point.
