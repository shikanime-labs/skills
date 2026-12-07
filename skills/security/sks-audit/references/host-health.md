# Host Health

Node-exporter-first, ssh for depth: enumerate `kubectl get nodes -o name`,
then read per-node root-fs use% (flag >= 90%, SD-card devices named),
failed units (drop `session-*.scope`), `nixos-upgrade.service`, and comin
flags (`up{job="comin"}`, `comin_last_build_failed`,
`comin_last_deployment_failed`) from the vmselect service proxy; ssh probes
explain a flagged host (`comin status`, `readlink /run/current-system`) —
never enumerate by ssh, the degraded host rotates day to day. Record per
host: node name, upgrade unit state, comin generation age, image-fs use%,
failed units. Dedup key: node + unit. Fastlane scope: none — host
remediation is operator-side, issue-only.

Completion check: every node carries a recorded line with its image-fs
percentage. Pitfalls: info-gauge DeployStale expressions are always-true,
comin never retries a failed build, and unrelabeled comin targets collapse
into one `127.0.0.1:4243` bucket.

Deep-dive commands: read `references/host-health.md` when sweeping
fleet host health, explaining a flagged host, or reclaiming disk on a
DiskPressure node or the runtime host (the remediation sweep lives there;
`sks-gc` no longer carries it).

## Fleet Host Health

- Orgs: `shikanime-labs` and `shikanime-studio`.
- Filing repo for fleet findings: `shikanime-labs/manifests`.
- Fleet cluster: nishir. Workstation reads go through
  `kubectl --context nishir-k8s-operator.<tailnet-domain> get --raw` and the
  vmselect service proxy
  (`monitoring-system/vmselect-vmks-victoria-metrics-k8s-stack:8481/proxy/select/0/prometheus`).
- Dedup key: node + unit — one issue per host+unit, updated by later runs.
- Fastlane scope: none — host remediation is operator-side, issue-only.

## Probe mechanics

Enumeration and thresholds stay on the node-exporter path; ssh is a depth
tool for flagged or metrics-absent hosts only. The ssh-degraded host rotates
day to day (nemishi 2026-11-16, fushi 2026-11-17) — an ssh-only enumeration
silently loses whichever host is degraded that day.

Per node, over the vmselect service proxy:

- Root-fs use%: `node_filesystem_avail_bytes{mountpoint="/"} /
  node_filesystem_size_bytes{mountpoint="/"}` — flag >= 90%, naming SD-card
  devices (`/dev/mmcblk0p2`) explicitly. Same-day drift of 15pp was observed
  (nemishi 80.3% → 95%), so the run-time value is the finding, not the last
  baseline.
- Failed units: `node_systemd_unit_state{state="failed"} == 1`, dropping
  `session-*.scope` (logged-out ssh scopes, cosmetic on every host).
- `nixos-upgrade.service` state from the same metric.
- Comin state: `up{job="comin"}` coverage, `comin_last_build_failed`,
  `comin_last_deployment_failed`, `comin_need_to_reboot`.

SSH depth probe (only when flagged or absent from `up{job="comin"}`):
`systemctl is-failed nixos-upgrade.service comin.service`, `comin status`
(generation, commit, build state), `readlink /run/current-system`,
`df -h /`. A banner-exchange timeout on a host that answers ping is
userspace degradation — itself a finding.

## Pitfalls

- `comin_deployment_info` is an info gauge: value always `1`, generation
  identity in the `commit_id` label. Any staleness expression doing
  `time() - <value>` is structurally always-true and fires from the moment
  the series exists (observed: five hosts, identical `2026-11-10T14:30:00`
  start). The shipped `CominDeployStale` rule has this defect — verify a
  DeployStale alert's expression against the live metric shape before
  trusting it.
- Comin never retries a failed build: `comin_last_build_failed == 1` pins
  the host on its old generation until something re-queues the build. The
  observed wedge was a dead remote-builder hop — journal line
  `cannot build on 'ssh-ng://builder@<host>...'` (sd-card nodes build via
  `ssh-ng://builder@nemishi...`, `modules/nixos/profiles/distributed.nix`).
- Hosts pinned to an old generation predate the comin scrape hostname
  relabel: their series collapse into one `instance="127.0.0.1:4243"` bucket
  with multiple hosts' `commit_id`s colliding, hiding per-host state. The
  fix generation carries the relabel but cannot deploy while the build is
  wedged — record the gap, do not trust the bucket.
- Cross-check `NodeSystemdServiceFailed` /
  `NodeFilesystemAlmostOutOfSpace` recording device and mountpoint: kubelet
  CSI globalmounts (`/var/lib/kubelet/plugins/...`) and macOS system volumes
  (`/System/Volumes/*`, workstation hosts) trip the same alertname while the
  host root fs is healthy.
- The comin forgejo remote can 503 on every poll while the github remote
  works — that is client-side evidence of forgejo volume pressure, not a
  comin defect; route it to the storage finding.

## Fleet node disk cleanup (Longhorn DiskPressure)

The 25% DiskPressure floor (`MinimalAvailable = 25% of Storage Max` on
`nodes.longhorn.io` disks) is physical: `storageReserved` tuning cannot pass
it; only free space does. Signature:
`Schedulable=False reason=DiskPressure ... CurrentAvailable <= MinimalAvailable`.
Non-destructive per-node sweep (reclaims containerd layers, journals, nix
store only — never user data):

```bash
ssh root@<node> '
  df -BM / | tail -1
  journalctl --disk-usage
  nix-store --gc --print-roots | wc -l
  export PATH=$PATH:/var/lib/rancher/rke2/bin \
          CRI_CONFIG_FILE=/var/lib/rancher/rke2/agent/etc/crictl.yaml
  crictl images --digests | wc -l
  journalctl --vacuum-size=500M
  timeout 240 nix-store --gc
  timeout 300 crictl rmi --prune
  df -BM / | tail -1'
```

- The rke2 PATH + `CRI_CONFIG_FILE` export is mandatory — bare `crictl`
  targets the wrong socket or exits 127 in scripted shells.
- Dry-run estimate first, mole-style: size each step before deleting
  (`journalctl --disk-usage`, `nix-store --gc --print-roots | wc -l`,
  `crictl images --digests | wc -l`) and report the pass as per-step
  reclaimed deltas (`df` before minus after), not a bare pass/fail — a
  step that reclaims nothing is dropped from the playbook, not re-run.
- `df` right after `rmi --prune` LAGS: containerd deletes blobs
  asynchronously; re-check `df` (or Longhorn `storageAvailable`) minutes
  later before judging the pass failed. Large layers report
  `DeadlineExceeded` yet still complete.
- Small MMC-boot nodes (fushi/minish/nemishi class) have little reclaimable
  overhead; the big wins live on NVMe nodes running inference images.
- Verify fleet-wide after: every `nodes.longhorn.io` disk `Schedulable=True`,
  every k8s node `DiskPressure=False`.
- Worked case (2026-10-28, sashina): prune + async GC freed ~300 GiB and
  flipped a `LocalReplicaSchedulingFailure` volume to `Scheduled=True` with no
  other action; volume-side procedure in `longhorn-volume-recovery`.

## Local node disk cleanup on the runtime host

Same discipline as the remote sweeps, applied to the runtime host's own
disk: estimate before deleting, record per-step reclaimed deltas, never
user data. On the macOS runtime host the applicable step is nix-store
garbage collection:

```bash
df -m / | tail -1                                    # before
nix-store --gc --print-dead | grep -c '^/nix/store'  # dry-run estimate
nix-store --gc                                       # reclaim
df -m / | tail -1                                    # after — per-step delta
```

- `--print-dead` lists exactly what `--gc` deletes — anything created
  after the estimate joins the set. The estimate is the gate: run it
  before any deletion, every time.
- `df` right after a large GC can lag on APFS while space is reclaimed
  asynchronously; re-check minutes later before judging the pass failed.
- The host is macOS/BSD: `df` has no `-BM` and there is no `timeout` —
  script with native commands — `df -m`, bare `nix-store --gc`.
- A step reclaiming nothing is dropped from the playbook, not re-run.
  Fleet-only steps — journalctl vacuum, crictl prune — do not exist on the
  host and stay out of this section.
- Worked case 2026-11-30: estimate found 4 dead paths, gc deleted 6,
  df moved 35262 MB to 37088 MB available — about 1.8 GB, from 32% to 30%
  capacity; `nix-env` generations were empty, so the generation step never
  ran.

Never-user-data invariant: nix-store gc removes only unreferenced store
paths; profiles, jj workspaces and skill state are never candidates —
the dry-run-first hard rule above governs every sweep in this skill.
