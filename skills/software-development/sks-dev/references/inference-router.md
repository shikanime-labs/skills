# Inference Router on nishir

Verified reference for the shikanime inference topology on nishir, read from
manifests `origin/main` at `f7ee72909`. Every path below is in
`shikanime-labs/manifests`; the app READMEs there are the source of record,
this file only maps what an agent needs to route a request or debug a pod.

## Topology

```text
User → Envoy AI Gateway (apps/inference/) → AIGatewayRoute
       matches on the x-ai-eg-model header
       ↓ backendRefs by priority
  halogen-flash  apps/halogen-flash  StatefulSet  qwen/qwen3.8-flash
  llama-cpp      apps/llama-cpp      StatefulSet  qwen/qwen3-embedding-4b
  remote providers (nous, openrouter, z-ai-openai, google, mistral,
  hetzner) for every other route key
```

Two route keys are served locally and nothing else. `qwen/qwen3.8-flash`
goes to `halogen-flash` at priority 0 with `modelNameOverride:
halogen-qwen4-35b-a3b`, then `nous`, then `openrouter`.
`qwen/qwen3-embedding-4b` goes to `llama-cpp` at priority 0, then `nous`,
then `openrouter`. Both rules live in
`apps/inference/base/aigatewayroute.yaml`.

The gateway plane (Gateway, EnvoyProxy, GatewayClass, AIGatewayRoute,
Backend, AIServiceBackend) stays in `apps/inference/base`. Do NOT merge the
serving workloads into `apps/inference/` — that was an explicit user
correction.

## halogen-flash

A single-node Strix Halo replacement for the llama.cpp RPC pair
(`peonist-ai/halogen-flash-server`), serving the Qwen4-35B-A3B checkpoint
`peonist-ai/halogen-qwen4-35b-a3b-ht4`. Qwen3.8-Flash-Next moved here: its
old unsloth GGUF is no longer served by llama.cpp.

- StatefulSet, 2 replicas, one pod per Halo node through `podAntiAffinity`
  on `kubernetes.io/hostname`.
- The `88Gi` memory request is the locked-RAM budget, not an estimate of
  RSS. Trimming it on the boot ledger alone breaks rescheduling after churn.
- Each replica holds its own prompt cache. The gateway hash-rings pod
  endpoints on `x-sks-session-id` (`backendtrafficpolicy.yaml`); hermes
  sends the value per conversation, and requests without it balance
  normally.

## llama-cpp

The embedding pool: a `llama-server` router (StatefulSet `llama-cpp`) placed
by `feature.node.kubernetes.io/pci-0380_1002.present` affinity with required
`podAntiAffinity` on `kubernetes.io/hostname`, one pod per Strix Halo MS-S1
node (`kushira`, `sashina`). Flash inference is served by `halogen-flash`
and remote providers, not by llama.cpp.

- An init container (`base/llama-cpp-prefetch/entrypoint.sh`) downloads each
  preset model into a per-replica 64Gi `longhorn-scratch` VCT.
- The router serves one resident model (`LLAMA_ARG_MODELS_MAX=1`, autoload
  on): the first request targeting a model loads it.
- VPA targetRef and Flux healthCheck are `kind: StatefulSet`.

## models-preset.ini shape

ConfigMap `llama-cpp-models-preset`, mounted at `/etc/llama-cpp/preset`,
from `apps/llama-cpp/base/llama-cpp-models-preset/models-preset.ini`:

```ini
[qwen/qwen3-embedding-4b]
model = /models/Qwen3-Embedding-4B-Q6_K/Qwen3-Embedding-4B-Q6_K.gguf
n-gpu-layers = 999
embeddings = true
```

- The section name MUST equal the `x-ai-eg-model` route value exactly; the
  router looks the requested model up by section name.
- Preset `model =` refs stay 1:1 with the prefetch script's `--include` and
  `--local-dir` pairs. Review enforces this.
- `embeddings = true` is per-model on purpose. Pod-wide
  `LLAMA_ARG_EMBEDDINGS=true` aborts generative models at first decode, and
  without the key `/v1/embeddings` returns 501.

## What is gone

- LWS: `infrastructure/lws` is absent from manifests and no leader/worker
  workload exists. Serving pods are plain StatefulSets.
- The llama.cpp RPC head and worker apps: removed when `halogen-flash` took
  over flash inference (manifests#2702).
- The 128 GB capacity table: it sized a multi-GGUF llama.cpp router that no
  longer exists. DeepSeek-V4-Flash, GLM-5.3-Flash and Qwen3.8-27B are
  remote-only.
