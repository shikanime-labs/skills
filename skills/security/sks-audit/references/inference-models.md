# Inference Model Drift

Outdated-model drift between the provider catalogs and the routed
inference AIGatewayRoutes in shikanime-labs/manifests. The scheduled
producer is the `6h-sync-inference-models` Hermes cron, monitor-gated by
`~/.hermes/scripts/inference-models-watch.py`; this surface defines what
counts as a finding when an audit pass or the producer enumerates.

Enumerate: fetch `https://openrouter.ai/api/v1/models` fresh in the same
run (public, keyless, works through the node HTTPS_PROXY; wrap in
retry-with-backoff) and read `apps/inference/base/aigatewayroute.yaml`.
Filter the catalog to the routed families — `qwen/`, `z-ai/`,
`google/gemini-`, `openai/gpt-`, `deepseek/`, `mistralai/mistral-large`
— dropping `:`-suffixed variants as observation, not finding, then
compare:

- `new-route` — a current flagship in an already-routed family with no
  Exact-match rule on `x-ai-eg-model`
- `stale-override` — a routed canonical id or a `modelNameOverride`
  absent from the fresh catalog

Identity is `<model id>:<drift kind>`; dedup on it against open
manifests PRs from the producer (branch `inference/models-YYYYMMDD`)
before filing. Fix path: the producer's draft PR per `sks-pr`. A new
family, provider, AIServiceBackend, or sops key is never a drift fix —
file an issue against the manifests repo instead.

Completion check: every routed family compared against the fresh
catalog — `sweep: N of N families enumerated`. A failed or empty
catalog fetch is a SCANERR pass, never a clean surface; the monitor
script replays its last snapshot on fetch failure
(`~/.hermes/cron/state/inference-watch/snapshot.txt`), so a network
blip cannot masquerade as mass catalog deletion.

## Inference Model Drift (deep dive)

- Re-measure before acting: enumerate off the fresh fetch, never off
  the monitor's injected diff — the catalog moves between ticks and a
  cron has no reviewer.
- Catalog noise: `:batch`/`:tee` variants and dated suffixes (`-0731`,
  `-1017`, `max-0902`) are one model, not new flagships; flag the base
  id only, never a variant.
- Family membership is family-prefix, not provider: `mistralai/
  mistral-large` filters to that prefix while the other families use
  the vendor prefix (`qwen/`, `z-ai/`, …) — an unfiltered compare
  files hundreds of phantom units.
- Fallback chains follow the existing route pattern: native provider at
  priority 0 when one exists, nous priority 1, openrouter priority 2,
  per-provider `modelNameOverride` translating the canonical id.
- Provider-native catalogs (mistral, deepseek, google APIs) need keys;
  OpenRouter is the only keyless vantage on automata. A model present
  on a provider but absent from OpenRouter is unverifiable here —
  record as observation, never a finding.
- Nothing on this surface merges: the producer opens and iterates the
  draft PR, closing it is an operator decision.
