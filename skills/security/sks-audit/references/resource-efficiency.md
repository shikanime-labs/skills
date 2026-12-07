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

- A reserve more than ~2x the measured slice is dead capital; a slice exceeding
  the reserve means the OS lives unprotected and the node dips below eviction
  floors — check whether eviction-hard ever fired. - Floor-class memory audits
  read `memory.current`/`unevictable` from the pod cgroup (or
  `container_memory_usage_bytes`), never `kubectl top`: cgroup workingset
  (`stats-summary` `workingSetBytes`) excludes locked file-backed memory. See
  `references/resource-efficiency.md` for the worked example
  and scale. - amdgpu GTT is charged to no cgroup at all — only the engine self-
  reports it. - Report reserved-vs-measured drift per node class alongside the
  existing request-vs-usage drift. The measured fleet baseline lives in
  `references/resource-efficiency.md`; refresh it at each
  audit pass.

Completion check: both axes carry recorded values per cluster, each finding
stating which axis it attacks and the evidence command behind it. Pitfalls:
a node at "48% used" can have under 8Gi requestable (requests squat, not
memory), so never report utilization percentages without the request
arithmetic beside them; an agent run eliminated by a route filter is real
CapEx saved even though no k8s metric moves.

## Reserve Efficiency — Measured Fleet Baseline

Facts backing the reserve-efficiency audit rules in SKILL.md. Measured
2026-12-03 (30d vmselect history + live
`/sys/fs/cgroup/system.slice/memory.current`).

## Workingset blind spot, worked example

`kubectl top` / stats-summary `workingSetBytes` exclude locked
file-backed memory: a pod holding 63 GiB of mlock'd mmap'd model
weights reports 3.6 GiB. The pod cgroup sees the full charge:
`file` 76-80 GiB, `unevictable` 63.1 GiB (the mlock), `anon`
15.7-16.4 GiB.

## amdgpu GTT

~17 GiB of GTT per Strix Halo inference engine is kernel driver memory,
charged to no cgroup. Only the engine self-reports it (startup ledger,
`/metrics`) or `/sys/class/drm/card0/device/mem_info_gtt_used`.

## Fleet baseline, 2026-12-03

| Node class | Nodes | Reserved | system.slice actual | 30d min MemAvailable | Verdict |
|---|---|---|---|---|---|
| Strix Halo GPU | kushira, sashina | 9 GiB (kube 4 + sys 2 + evict 3) | 1.7 / 2.5 GiB | 0.59 / 10.92 GiB | over-provisioned ~2.5 GiB; eviction floor kept — kushira breached it |
| 16 GiB small | ashira, manash, nalsha | 2 GiB (1 + 0.5 + 0.5) | 3.8 / 4.3 / 2.3 GiB | 0.11 / 0.13 / 0.65 GiB | under-provisioned, OS unprotected |
| SD-card | minish | ~1 GiB | 2.5 GiB | 0.71 GiB | under-provisioned |

Data gaps at measurement: nemishi (rpi5), fushi — offline.
