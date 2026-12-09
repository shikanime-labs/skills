---
name: sks-model-sync
description:
  "Use when creating or tuning the inference model-sync cron: the"
  "monitor-gated producer that plans model migrations via PRs."
version: 0.1.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - cron
      - inference
      - models
      - migration
      - sweep
    related_skills:
      - sks-cron
      - sks-sweep
      - sks-audit
      - sks-pr
      - sks-edit
platforms:
  - linux
---

# Inference Model Sync

Keeps the inference AIGatewayRoutes in shikanime-labs/manifests current
with the provider model catalogs: a monitor-gated producer cron that
sends a migration plan and iterates the migration via GitHub PRs.

## When to Use

- Create, edit, or tune the inference model-sync cron or its monitor.
- Add a routed model family to the watch.
- Debug a skipped or noisy tick, or a duplicate migration PR.

Don't use for: the drift finding taxonomy — `sks-audit`
`references/inference-models.md` owns it; cron job conventions —
`sks-cron`; sweep runtime traps — `sks-sweep`; PR conventions —
`sks-pr`.

## The Job

- Hermes cron `6h-sync-inference-models`, every 6h, monitor-gated.
  Monitor: `scripts/inference-models-watch.py` fetches the keyless
  OpenRouter catalog, filters to the routed families (`qwen/`, `z-ai/`,
  `google/gemini-`, `openai/gpt-`, `deepseek/`,
  `mistralai/mistral-large`), drops `:`-suffixed variants, prints
  sorted ids. Unchanged output = silent tick; on fetch failure it
  replays the last snapshot so a network blip never looks like mass
  catalog deletion.
- Conforms to the fleet standards: `sks-cron`
  `<frequency>-<verb>-<subject>` naming, core-seven toolsets,
  `context_from == ['self']` continuity; `sks-sweep` read-only
  discovery with re-measure. The job loads skills
  `[sks-sweep, sks-edit, sks-pr]`.
- Surface file: `apps/inference/base/aigatewayroute.yaml` — routes
  match canonical ids on `x-ai-eg-model`, backendRefs fan out native
  provider priority 0 / nous 1 / openrouter 2 with per-provider
  `modelNameOverride`.

## Procedure

1. **Watch a family** by adding its catalog prefix to `FAMILIES` in
   the monitor script; the next tick re-baselines automatically.
2. **Plan-send**: the producer re-fetches the catalog fresh every run
   (never off the injected diff) and enumerates drift units with
   identity `<model id>:<drift kind>` — `new-route` or
   `stale-override` — then delivers the ordered migration plan.
3. **Iterate via GitHub**: dedupe against open producer PRs (branch
   `inference/models-YYYYMMDD`, author yorha-operator), apply
   remaining units matching the existing route pattern, commit with
   `git commit -s`, push, open or update the DRAFT PR. Never merge,
   never mark ready.
4. **Close with status**: plan size, units migrated this run, units
   remaining, PR URL. `NO CHANGE` when the fresh pass finds nothing.

A new family, provider, AIServiceBackend, or sops key is never a drift
fix — that is an issue, not a PR unit.

## Pitfalls

- Variant and dated suffixes (`:batch`, `:tee`, `-0731`) are one model
  with a variant, not new flagships — flag the base id only.
- Family filtering is by vendor prefix; an unfiltered compare files
  hundreds of phantom units.
- `python3 -c` and heredocs are approval-blocked under cron — file
  scripts only; scratch under `~/.hermes/cache/scratch`.
- The monitor output must stay deterministic (sorted, no timestamps)
  or every tick looks changed and the gate never sleeps.

## Verification

- Monitor: two consecutive hand-runs produce byte-identical output;
  a forced failure (bad URL) prints the previous snapshot, never
  empty.
- Cron store: name, toolsets, `context_from`, and the skills list
  read back as configured.
- Producer: a re-run dedupes instead of spawning twin PRs; the plan
  and counts appear in the delivered reply.

## See also

- `sks-audit` `references/inference-models.md` — the drift finding
  taxonomy this producer implements.
- `sks-cron` — job naming, toolsets, idempotency keys.
- `sks-sweep` — the sweep recipe and runtime traps.
- `sks-pr` — draft PR conventions.
