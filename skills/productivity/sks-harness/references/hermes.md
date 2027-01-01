# Hermes reference

Read this file when running under the Hermes harness. Other harnesses ship their
own task-ledger toolset; catalog skill bodies stay harness-neutral and name
their toolsets only through the harness mapping files routed by
`references/harness.md`. Sections below are tagged with the primitive surfaces
of that interface. The ledger, board, delegation, and scheduler sections each
locate the skill that carries that detail.

## (a) Skill discovery and loading

The catalog installs into `~/.hermes/skills/`. Read enabled skill state
with `hermes skills list --enabled-only`; the `hermes skills` resync of
this catalog runs through `sks-curate`.

## (b) Execution ledger

Carried in `sks-task` `references/hermes.md`.

## (c) Work board

Carried in `sks-task` `references/hermes.md`.

## (d) Delegation and fan-out

Carried in `sks-task` `references/fan-out.md`.

## (e) Scheduling

Carried in `sks-schedule` `references/hermes.md`.

## (f) CLI and config surface

The `hermes` CLI is the harness's own operation surface outside a
session — taps and the `hermes skills` resync of this catalog run
through it (`sks-curate`). Skill bodies never invoke it directly;
Hermes-specific operation loads through this file.

- Read card state from a shell with
  `hermes kanban --board <slug> list --tenant <tenant> --json` — `--board`
  precedes the subcommand, and cards are not rows in the profile's
  session store.
- The home layout is `~/.hermes/`: `kanban.db`, `state.db`, `sessions.db`,
  `cron/`, `skills/`, plus gateway state.
- A profile whose MCP servers or peers fail with an unresolved variable or a
  401 is missing credentials in its own `.env`: read
  `references/hermes-credentials.md`.
- Pod gh extensions come from the image; in-pod `gh extension install`
  fails on the read-only store, so a missing extension needs an image change.
- The admission gate counts active cards against the limit — REFUSE at
  or over, ADMIT below. A harness without `hermes` has no kanban read: the
  Projects verdict alone decides.
- `terminal(background=true)` can reject `notify` — bool and list forms
  alike, "notify must be true/false or a list" — a parameter-coercion quirk,
  not a bad value; retrying the same parameter is the wasted round trip.
  Launch the job with `heartbeat=<seconds>` instead: it implies
  notify-on-exit and adds liveness ticks, harmless for a one-shot job.
- A background wrapper that redirects a script's output and then echoes
  its own line exits 0 whatever the script returned: a landing script
  that stopped on `STOP: gates moved` with `exit=1` was reported as exit
  code 0. Read the script's own `exit=` line, or let the wrapper exit
  with the script's status.

```bash
hermes kanban list --assignee <profile> --json \
  | jq -e --argjson limit "$LIMIT" '[.[]\
      | select(.status == "running" or .status == "review")]
    | "kanban active=\(length) limit=\($limit) "
      + (if length >= $limit then "REFUSE" else "ADMIT" end)'
```

## Long-term memory

The `honcho` provider, where a profile enables it. When its tools are not
loaded, skip this layer.

- `honcho_context` gives the standing snapshot, `honcho_search "<words>"` a past
  fact. Use both to recall.
- `honcho_conclude` records one line per durable lesson. It takes the text
  inline, never a file path.

What to record where: `sks-doc` `references/knowledge.md`.

## Media and Screen

The harness carries a visual surface beside the six primitives:

- `vision_analyze` loads an image — local path, url, or screenshot
  capture path — into the conversation so the agent can see it. The
  fleet's default models accept images, but Hermes only knows it from
  `providers.shikanime.models.<model>.supports_vision: true`, because no
  catalog lists the routers. Without that, or with an `auxiliary.vision`
  model set, the agent gets a written description instead of the image.
  `vision.replay_recent_images` replays recent ones on follow-up turns.
- Agent Screen streams a per-agent desktop: TigerVNC and Xfce are
  baked into the automata containerdisk, so
  `hermes computer-use screen status` reports installed and stays the
  probe. The ephemeral root drops the screen at every boot, but
  `bot_desktop.auto_start: true` in the profile config brings it back
  on the first `computer_use` or headed-browser call, and the idle
  auto-stop (`bot_desktop.idle_stop_minutes`, default 30) takes it
  down when unused. A human views it in Hermes Desktop under Bots →
  this bot → Screen.
