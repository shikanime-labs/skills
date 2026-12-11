# Harness primitive interface

Read this file when a catalog skill needs the neutral name of a harness
primitive, or alongside the mapping file of the harness in use. Catalog
skill bodies stay harness-neutral: they name only the primitive surfaces
defined here. The per-harness mapping file carries the concrete commands,
tool names, and paths.

## The rule

Catalog skills name only the neutral primitive; the harness mapping file
(`references/<harness>.md`, loaded when running under that harness)
carries the concrete commands and paths. A skill body never carries a
harness's command tokens — the grep proof is zero board, ledger, or CLI
tokens in a `SKILL.md` body outside `references/` pointers.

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

## Mapping table

All mapping files live in `references/` of this skill.

| Primitive surface   | Hermes       | Mistral Vibe | AutoClaw       | dsh       |
| ------------------- | ------------ | ------------ | -------------- | --------- |
| (a) skill surface   | `hermes.md`  | `vibe.md`    | `autoclaw.md`  | `dsh.md`  |
| (b) ledger          | `hermes.md`  | `vibe.md`    | `autoclaw.md`  | `dsh.md`  |
| (c) board           | `hermes.md`  | `vibe.md`    | `autoclaw.md`  | `dsh.md`  |
| (d) delegation      | `hermes.md`  | `vibe.md`    | `autoclaw.md`  | `dsh.md`  |
| (e) scheduler       | `hermes.md`  | `vibe.md`    | `autoclaw.md`  | `dsh.md`  |
| (f) operator surface | `hermes.md` | `vibe.md`    | `autoclaw.md`  | `dsh.md`  |

## Adding a harness

1. Study the install — home layout, config file, state files — and its
   public docs; ground every claim in a read source, not generic advice.
2. Write `references/<harness>.md` mapping all six surfaces to
   concrete paths and commands, each section tagged with its primitive.
3. Add the column to the mapping table above and a load condition in
   `SKILL.md` ("when running under <harness>").
4. Never add the harness's command tokens to a skill body.
