---
name: sks-audit-resource-efficiency
description:
  "Use when auditing resource efficiency: applicative spend versus reservations, VPA targets, per-node request arithmetic."
version: 0.2.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - audit
    related_skills:
      - sks-audit
      - sks-issue
      - sks-fastlane
platforms:
  - linux
  - macos
  - windows
---

# Resource efficiency

Capacity spend over the cluster, on two axes ranked by leverage. Applicative
first — the workload consuming less for the same output: automata runs that
route-level or job-level primitives eliminate (webhook `deliver_only`,
`filters`, `coalesce`; cron `no_agent` script-only jobs; skill and
reasoning-effort pins), and chat-session primitives standing in for manual
re-prompts (`/goal` loops, `/review` subagents) — slash
subcommands are interactive-session constructs, inert in webhook and cron
prompts. Reservation second — what the workload books: VPA targets against
pod requests, `minAllowed` floors the recommender ignores, per-node request
arithmetic (read the scheduler's numbers, not usage percentages). Read
`kubectl get vpa -A -o json`, sum per-node requests from
`kubectl get pods -A -o json`, and pull automata spend from the gateway's
run records where a billing surface exists. Record every number before
drawing any conclusion; a reservation number without its applicative
counterpart is half a finding. Fastlane scope: values bump, request tweak.
Findings that need an operator capacity call (floors, caps, replica counts)
are issue-only.

## Reserve efficiency (kubelet + memcg)

Per node, compare `kube-reserved`+`system-reserved` against live
`/sys/fs/cgroup/system.slice/memory.current` over SSH, and read 30d
eviction-floor proximity from vmselect:
`min_over_time(node_memory_MemAvailable_bytes[30d])` per instance.

- A reserve more than ~2x the measured slice is dead capital; a slice
  exceeding the reserve means the OS lives unprotected and the node dips
  below eviction floors — check whether eviction-hard ever fired.
- Floor-class memory audits read `memory.current`/`unevictable` from the
  pod cgroup (or `container_memory_usage_bytes`), never `kubectl top`:
  cgroup workingset (`stats-summary` `workingSetBytes`) excludes locked
  file-backed memory. See `references/reserve-efficiency.md` for the
  worked example and scale.
- amdgpu GTT is charged to no cgroup at all — only the engine
  self-reports it.
- Report reserved-vs-measured drift per node class alongside the
  existing request-vs-usage drift. The measured fleet baseline lives in
  `references/reserve-efficiency.md`; refresh it at each audit pass.

Completion check: both axes carry recorded values per cluster, each finding
stating which axis it attacks and the evidence command behind it. Pitfalls:
a node at "48% used" can have under 8Gi requestable (requests squat, not
memory), so never report utilization percentages without the request
arithmetic beside them; an agent run eliminated by a route filter is real
CapEx saved even though no k8s metric moves.
