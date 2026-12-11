# AutoClaw reference

Read this file when running under AutoClaw, the openclaw-compat install
whose state home is `~/.openclaw-autoclaw/`. Sections are tagged with
the primitive surfaces of `references/harness.md`. Every path below was
read in the local install; public behavior of the upstream
`autoclaw` CLI (github.com/tsingliuwin/autoclaw, `npm install -g
autoclaw`) is marked "upstream docs".

## (a) Skill discovery and loading

- Skills live in `~/.openclaw-autoclaw/skills/<name>/`, each a directory
  with `SKILL.md` plus `references/`, `evals/`, `scripts/` (observed:
  `cpn-release-patch`). A workspace-local copy sits in
  `workspace/skills/`.
- Config gates in `openclaw.json`: `skills.limits.maxSkillsPromptChars =
  30000`, `skills.allowBundled = ["__none__"]` (bundled skills off), and a
  per-agent allowlist at `agents.list[].skills` (observed on
  `auto-legal-global`).
- Upstream docs: `autoclaw` also scans `~/.autoclaw/skills/` and
  `.autoclaw/skills/`, with `autoclaw skill list|install|remove|pack`.

## (b) Execution ledger

- `session-goals.json` in the state home holds `goals` keyed by session
  key `agent:<agentId>:<hash>` — one goal per session, the ledger entry
  per work item.
- Fields observed: `schemaVersion`, `id`, `objective`, `status`
  (`active` / `blocked` / `complete`), `brief`, `progressSnapshot`,
  `lastStatusNote`, `blockedAt`, `completedAt`, token counters.
- `goal-mode-sessions.json` lists the sessions currently running in goal
  mode (`sessions` + `agents` maps).

## (c) Work board

- `agent-team-sessions.json` is the team registry: `{sessions, agents,
  runs}` — `sessions` maps team session keys, `agents` the member agents,
  `runs` the active team runs. Team runs are the board.
- Per-agent state lives under `agents/<id>/` (`agent/`, `sessions/`,
  `workspace/`).
- No card graph exists: dependency wiring and joins ride the issue plus
  the goals ledger (the degradation rule of `references/harness.md`).

## (d) Delegation and fan-out

- `agents.list[]` in `openclaw.json` defines named agents, each with its
  own `workspace` and `model` (observed: `main`, `auto-coder`,
  `auto-designer`, `auto-legal-global`). Spawning a named agent is the
  delegation primitive.
- `agents.list[].subagents.allowAgents` gates who may spawn whom;
  `agents.defaults.subagents` caps the fan-out: `maxConcurrent = 16`,
  `maxChildrenPerAgent = 10`, `runTimeoutSeconds = 1200`.
- Upstream docs: `autoclaw batch tasks.jsonl -y -c 4 --resume` runs swarm
  tasks in parallel with resume support.

## (e) Scheduling

- `cron/jobs.json` holds `jobs[]` with `id`, `name`, `enabled`,
  `deleteAfterRun`, `agentId`, `sessionKey`, `schedule`, `sessionTarget`,
  `wakeMode`, `payload`, `delivery`, `state`.
- Observed shape: `schedule.kind = "at"` with an ISO `at` timestamp
  (cron expressions per the openclaw-compat docs), `sessionTarget =
  "isolated"`, `payload = {kind: "agentTurn", message: "..."}`,
  `delivery = {mode: "announce", channel: "none", bestEffort: true}`,
  `state.lastRunStatus`.
- The stable job `id` is the idempotency key: re-creating a job with the
  same id dedupes instead of spawning twins.

## (f) CLI and config surface

- Config file: `~/.openclaw-autoclaw/openclaw.json` (runtime copy
  `openclaw.runtime.json`). Key sections observed: `gateway.mode =
  "local"`, `agents` (above), `tools.fs.workspaceOnly = true`,
  `tools.exec.security = "full"` with `ask = "off"`, `models.providers`,
  `auth.profiles` / `auth.order`, `plugins.load.paths` (points at
  `/Applications/AutoClaw.app/Contents/Resources/extensions`),
  `plugins.entries`, `hooks.internal.entries`, `session.reset`,
  `diagnostics`.
- The desktop app is the Electron bundle `/Applications/AutoClaw.app`;
  the default agent workspace is `~/.openclaw-autoclaw/workspace`.
- State: `state/openclaw.sqlite` (central store), `memory/<agent>.sqlite`
  (per-agent memory), `hooks/` (hook payloads), `logs/` (gateway logs).
- Upstream docs: the `autoclaw` CLI runs one-shot tasks (`autoclaw
  "<task>" -y -n`) and batches; the local install drives the same config
  through the app.
