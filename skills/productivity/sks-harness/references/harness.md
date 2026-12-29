# Harness primitive interface

Read this file when a catalog skill needs the neutral name of a harness
primitive, or alongside the mapping file of the harness in use. Catalog
skill bodies stay harness-neutral: they name only the primitive surfaces
defined here. The per-harness mapping file carries the concrete commands, tool
names, and paths for (a) and (f), and locates the skill that carries each of
(b)–(e).

## The rule

Catalog skills name only the neutral primitive; the harness mapping file
(`references/<harness>.md`, loaded when running under that harness)
carries the concrete commands and paths, or locates the skill that does. A skill
body never carries a harness's command tokens — the grep proof is zero board,
ledger, or CLI tokens in a `SKILL.md` body outside `references/` pointers.

## The six primitive surfaces

Every harness maps six surfaces. A mapping that cannot fill one says so
and states the degradation rule.

### (a) Skill discovery and loading

Neutral name: the skill surface. Provides where skill directories live,
how a skill loads into a session, and the frontmatter contract (name
equals the directory, description carries the trigger).

### (b) Execution ledger

Neutral name: the ledger. Provides the todo toolset recording one entry
per work item, complete only on read-back evidence, skipped with a
reason when the item does not apply. The ledger is the execution record;
status prose only reports outcomes.

### (c) Work board

Neutral name: the board. Provides the live execution state of work units
— cards, goals, or team runs — with dependency wiring, blocking, and
completion metadata. A harness without a board degrades to the issue
plus the ledger; the doctrine holds, the board is implicit.

### (d) Delegation and fan-out

Neutral name: delegation. Provides spawning child agents, in-process or
isolated, and the rule for delegate versus board.

### (e) Scheduling

Neutral name: the scheduler. Provides cron-style jobs that run a prompt
on an interval or at a time, keyed by a stable idempotency key. A
harness without a scheduler records the no-op.

### (f) CLI and config surface

Neutral name: the operator surface. Provides the harness's own CLI, its
config file and home layout, and how this catalog installs or resyncs
into it.

### Task surface selection

A task notion routes to a surface by its lifetime and audience, never
by the harness's word for it:

- Session-scoped personal items: the ledger surface. One entry per
  work item, complete only on read-back evidence.
- Work that must outlive the session, needs an audit trail, or feeds
  a dispatcher: the board surface. In-process, session-scoped work
  goes to delegation instead; the fan-out dies with the session.
- Dependency-ordered units other actors consume: the GitHub issue
  tree — problem statement and acceptance ledger on the issue,
  sub-issues and tasklists as the visible work set. The write
  mechanics are `sks-triage`'s relationship procedure; this interface
  never restates them.
- Work gated on a time or an external event: the scheduler surface,
  parked until the gate lifts.
- An objective that must survive automatic continuation rounds: the
  goals surface, where the harness maps one. A task tree layered
  under the goal decomposes it into checkable leaves.

### Capability and forge boundaries

Sessions and threads provide context and goal continuity; they are not
another work ledger. Profiles provide persona, capabilities, and assignment;
they do not own card lifecycle, triage, or SDLC policy. A subagent owns one
bounded leaf and its evidence. A worktree provides git isolation, not
durability by itself.

Forge boundary: internal task splitting stays in the harness. The GitHub
issue tree is for externally visible decomposition or an explicit user
request, never a systematic precursor. A PR may have no linked issue. When a
webhook originates from an issue, traverse the existing issue/card with
idempotency and coalescing instead of creating a duplicate unit.

The mapping table below names, per surface and harness, the file that carries
the concrete primitives. A skill that plans tasks routes here; it never
carries a second task vocabulary.

## Mapping table

Each cell names the file that carries the detail for that surface. A bare file
name is this skill's own `references/<harness>.md`, which implements (a) and
(f); the other cells name the axis skill that acts on the surface, and the
matching section of the mapping file is a one-line locator to it.

| Primitive surface    | Hermes                                | Mistral Vibe                        | dsh                                 | Claude Code                         |
| -------------------- | ------------------------------------- | ----------------------------------- | ----------------------------------- | ----------------------------------- |
| (a) skill surface    | `hermes.md`                           | `vibe.md`                           | `dsh.md`                            | `claude.md`                         |
| (b) ledger           | `sks-task` `references/hermes.md`     | `sks-task` `references/vibe.md`     | `sks-task` `references/dsh.md`      | `sks-task` `references/claude.md`   |
| (c) board            | `sks-task` `references/hermes.md`     | `sks-task` `references/vibe.md`     | `sks-task` `references/dsh.md`      | `sks-task` `references/claude.md`   |
| (d) delegation       | `sks-task` `references/fan-out.md`    | `sks-task` `references/fan-out.md`  | `sks-task` `references/fan-out.md`  | `sks-task` `references/fan-out.md`  |
| (e) scheduler        | `sks-schedule` `references/hermes.md` | `sks-schedule` `references/vibe.md` | `sks-schedule` `references/dsh.md`  | `sks-schedule` `references/claude.md` |
| (f) operator surface | `hermes.md`                           | `vibe.md`                           | `dsh.md`                            | `claude.md`                         |

## Adding a harness

1. Study the install — home layout, config file, state files — and its
   public docs; ground every claim in a read source, not generic advice.
2. Write `references/<harness>.md` mapping (a) and (f) to concrete paths and
   commands, each section tagged with its primitive, with a one-line locator in
   each of (b)–(e); carry that harness's detail in the files the table names.
3. Add the column to the mapping table above and a load condition in
   `SKILL.md` ("when running under <harness>").
4. Never add the harness's command tokens to a skill body.
