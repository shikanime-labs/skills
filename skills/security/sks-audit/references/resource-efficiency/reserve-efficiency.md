# Reserve Efficiency — Measured Fleet Baseline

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
