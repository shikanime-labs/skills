# Inference Router (nishir)

## Contents

- [Architecture](#architecture)
- [Serving workloads](#serving-workloads)
- [Gateway plane](#gateway-plane)
- [models-preset.ini shape](#models-presetini-shape)

Verified reference for the shikanime inference topology on nishir. The
router plane this document used to describe is gone: flash inference
moved to the gufo StatefulSet, the llama.cpp RPC pair was
removed (manifests#2702), and `apps/llama-cpp/` is embedding-only.
Everything the local boxes do not serve rides remote providers.

## Architecture

```text
User → Envoy AI Gateway (apps/inference/) → AIGatewayRoute rules
       matched on the x-ai-eg-model header
         mistralai/mistral-nano-latest
                                  → Backend gufo
                                  → StatefulSet apps/gufo
         shikanime/mesh-auto, qwen/qwen-35b-a3b-latest
                                  → Backend nishir-mesh
                                  → llama.cpp on the workstations
         qwen/qwen3-embedding-4b → Backend llama-cpp
                                  → StatefulSet apps/llama-cpp
         everything else         → remote providers (nous, openrouter,
                                  z-ai, mistral, hetzner, ...)
```

Route rules match the `x-ai-eg-model` request header, not the body's
`model` field. A rule's `backendRefs` are priority-ordered: the local
backend floors at priority 0, remote tiers fill the higher priorities,
and each tier may rewrite the id with `modelNameOverride`.

## Serving workloads

gufo runs on the Strix Halo nodes (`sashina`, `kushira`): required
nodeAffinity on `feature.node.kubernetes.io/pci-0380_1002.present` and the
`shikanime.studio/inference` toleration. llama-cpp runs on the UM880 nodes
(`pci-0300_1002.present`). Both have a required podAntiAffinity on
`kubernetes.io/hostname`.

- **gufo** (`apps/gufo/`) — two replicas, one per Halo node, run the
  [Gufo](https://github.com/gufo-org/gufo) engine with Mistral 5 Nano: Gufo
  model id `nemochonk-nano-95b-a7b-q4`, served model id
  `nemochonk-nano-95b-a7b`, route key `mistralai/mistral-nano-latest`. The
  `shikanime/flash-auto` and `shikanime/pro-auto` aliases fall back to it
  after Z.ai and Mistral. 8 sessions of 262,144 tokens, 112Gi memory
  request. Gufo downloads the weights on the first start. Metrics are
  `gufo_*` and `llamacpp:*` on port 8731; `/ready` answers 200 once the
  model can serve.
- **llama-cpp** (`apps/llama-cpp/`) — two replicas, embedding-only,
  serves `qwen/qwen3-embedding-4b` (Qwen3-Embedding-4B-Q6_K GGUF,
  2560 dims). The `model-prefetch` init container pulls the checkpoint
  into the `cache-huggingface` claim; `llama-server` reads the preset
  ConfigMap below.
- **nishir-mesh** (`apps/inference/components/nishir-mesh/`) — a Tailscale
  Service that NixOS workstations join by importing
  `modules/nixos/profiles/inference.nix` in machines. They serve Qwen4 35B
  with llama.cpp and may be off, so its routes give up connecting after 2
  seconds. `shikanime/mesh-auto` goes there first, then to gufo;
  `qwen/qwen-35b-a3b-latest` goes there first, then to nous and openrouter;
  `shikanime/flash-auto` goes there last.
- **Everything else is remote** — z-ai, mistral, hetzner, deepseek,
  openai, google, meta, nous, openrouter. On the cluster, only gufo and
  llama-cpp need local GGUF capacity.

## Gateway plane

`apps/inference/base/` carries the plane objects: `aigatewayroute.yaml`
(the route table), `backend.yaml` and `aiservicebackend.yaml` (the
remote providers; gufo's and llama-cpp's backends live in their own apps),
`backendsecuritypolicy.yaml` (provider keys), `httproute.yaml`, and
`httproutefilter.yaml`. Do NOT merge the serving StatefulSets into
`apps/inference/` — that was an explicit user correction.

## models-preset.ini shape

`apps/llama-cpp/base/llama-cpp-models-preset/models-preset.ini`, mounted
at `/etc/llama-cpp/preset` from ConfigMap `llama-cpp-models-preset` and
read via `LLAMA_ARG_MODELS_PRESET`:

```ini
[qwen/qwen3-embedding-4b]
model = /models/Qwen3-Embedding-4B-Q6_K/Qwen3-Embedding-4B-Q6_K.gguf
n-gpu-layers = 999
embeddings = true
```

Section names are the `modelNameOverride` values the gateway sends, so
the router resolves each request to the right local checkpoint with no
id rewrites. The route key exists in
`apps/inference/base/aigatewayroute.yaml`.
