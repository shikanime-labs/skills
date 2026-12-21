# AutoClaw reference

Read this file when running under AutoClaw, the openclaw-compat install whose
state home is `~/.openclaw-autoclaw/`. Sections are tagged with the primitive
surfaces of `references/harness.md`. Every path below was read in the local
install; public behavior of the upstream `autoclaw` CLI
(github.com/tsingliuwin/autoclaw, `npm install -g autoclaw`) is marked "upstream
docs". The ledger, board, delegation, and scheduler sections each locate the
skill that carries that detail.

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

Carried in `sks-task` `references/autoclaw.md`.

## (c) Work board

Carried in `sks-task` `references/autoclaw.md`.

## (d) Delegation and fan-out

Carried in `sks-async` `references/harness-delegation.md`.

## (e) Scheduling

Carried in `sks-schedule` `references/autoclaw.md`.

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
