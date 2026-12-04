# Fleet Ledger

Tracked findings, known flappers, confirmed resolutions, and unfiled
carry-over. Read before dedup; append after every sweep. Entries here are
tracked — list them in the report, never re-file them on sight.

## Known-flapping objects (do not re-file on sight)

- descheduler cronjob liveness-refused pods (tracked #3457/#3220).
- cdi-operator readyz refused churn (#3326).
- grafana 503 readiness (#3447).
- halogen-flash-0/1 probe timeouts (#3463/#3396).
- envoy-shikanime-* proxy churn on nemishi (#3220).
- cert-manager-webhook recreate loop (#3446).
- nemishi disk alerts (#3417/#3028).
- telsha APFS (#3445).
- CominBuildFailed/DeployStale (#3475/#3415/#3416).
- matrix-discord-media pod-network SLO page (#3433).
- matrix.taila659a.ts.net pod-network SLO page (#3482).
- VPA admission ErrImagePull on fushi when its resolver times out
  (#3480).
- NFD worker fushi Unauthorized crashloop (#3481).
- Longhorn hourly/every-6h snapshot jobs failed once each Nov 28
  (BackoffLimitExceeded), latest runs succeeded — KubeJobFailed alerts
  stale; watch, don't file unless it recurs.

## Tracked findings by sweep

### 2026-11-27

- canal kube-flannel crashloop on minish, healthz :8081 bind collision
  (#3524) — distinct from fushi class #3395.
- vmstorage-0 DiskRunsOutOfSpace >80% of 64Gi + orphaned replica-1 PVC
  (#3525).
- Node-resolver health gap filed (#3526).
- Wakabox CI: #1727 closed COMPLETED 2026-11-26T09:02; 2026-11-28 the
  repo was absent from all three org repo lists and
  `gh run list -R shikanime-labs/wakabox` 404'd — resolution was
  unverifiable then, verified 2026-11-29 (below); stop probing.

### 2026-11-28

- mautrix-signal/slack crashloop: renovate v26 major group downgraded
  bridges below migrated crypto schema v23 (#3534) — forward-only fix,
  rollback re-triggers refusal.
- fushi tailnet-offline-while-Ready: tailscaled-autoconnect failed state,
  node stays Ready so no k8s signal (#3535).
- immich TargetDown: v3.4.2 answers 400 to GET /metrics on :8081, scrape
  contract broken by #3513 bump (#3536).

### 2026-11-29

- core-dns TargetDown 12d = shana ghost series: shana remote-write lands
  unattributed, `inlineRelabelConfig` under remoteWrite never applied;
  read = vmselect series API, ghost has no prometheus/cluster label
  (#3542).
- llama-cpp scrape down 7d+, no TargetDown: VMServiceScrape params name
  qwen3-embedding-8b, aigatewayroute.yaml declares 4b (#3543).
- Longhorn kushira default disk 76.7% of 1.9Ti, warning active 6d
  (#3544).

### 2026-12-01

- Longhorn FailedSnapshotDataIntegrityCheck workspaces-0 (pvc-7b8bdf9a),
  snapshot pruned after fail, no rule watches class (#3573).
- nemishi node-wide probe-timeout restart storm: envoy-gateway 241,
  engine-image 140, canal 47, metrics-server 47 restarts; canal
  calico-node liveness timeouts on NEMISHI (1944 events, 29 restarts —
  third node after #3395 fushi/#3524 minish, likely IO-saturation
  symptom per #3417/#3458) folded in (#3574).
- Longhorn recurring-job failure-direction gap + stale KubeJobFailed
  (hourly/every-6h failed Nov 30, successors Complete) (#3575).

### 2026-12-03

- gitea-mirror-data PVC 96.7% / fs 3.28% free on sashina, 2 alerts
  active (#3626) — the 2026-11-30
  LonghornVolumeActualSpaceUsedWarning + NodeFilesystemAlmostOutOfSpace
  xfs warning on this volume is this finding, not a new one.
- inference.i serves no HSTS — sole responding public host without it,
  re-verified 12-03 (#3627); fix is fastlane-eligible (header addition).
- Workload auth-failure surface gap filed (#3628).
- NodeLocalDNSForwardHealthcheckFailing critical nemishi + canal
  rke2-canal-8xpw5 BackOff 1517: downstream of #3574 nemishi storm, do
  not file separately.
- NodeSystemdServiceFailed nemishi (tailscaled-autoconnect +
  systemd-coredump): #3535 class recurred on a second node (#3535
  closed); fold under #3574 unless tailnet leg actually drops.

### 2026-12-04

- rke2 1.36 IS LIVE: control plane + x86 nodes v1.36.6+rke2r1 since the
  00:26Z c555305 wave; SBCs (fushi/minish/nemishi) pinned v1.35.8 by
  #3416 → KubeVersionMismatch chronic until unpin, do not file
  separately.
- Authelia rollout wedged by the #3448 key rotation: storage
  encryption_key rotated without the authelia storage-encrypt CLI, new
  RS fatal startup check, old RS mounts deleted secret (#3648).
- Comin switch status 4 on ashira/sashina/manash/kushira during that
  wave (rke2-server + tailscale-serve units failed at activation,
  recovered on retry; ledger stays failed) (#3649).
- Workload restart-pressure gap filed (#3650); engine-image-ei on minish
  912 restarts Ready=true.

## Resolutions confirmed

- 2026-11-29: Wakabox — workflow `Wakabox` now state=deleted on
  machines, #1727 closed COMPLETED — resolution verified (was
  unverifiable 11-28).
- 2026-11-29: #3524 minish canal — pod 2/2 Running 0 restarts —
  resolved.
- 2026-11-29: fushi KubeNodeNotReady/KubeletInstanceUnreachable cleared
  (node Ready, tailnet still offline per #3535).
- 2026-12-01: config-kubevirt kustomize BuildFailed (kubevirt-cr.yaml
  'URL is a git repository') self-healed — Ready=True same read,
  transient fetch flake; watch, don't file unless it recurs.
- 2026-12-01: vlogs-vlstorage-1 spec-stat failure self-healed:
  rescheduled nalsha, Running 0 restarts.
- 2026-12-01: apps-lidarr Ready=Unknown was mid-reconciliation
  health-check window, not stuck.
- 2026-12-01: console PR #3036 CI red→green same day (flake); skills
  feat/split-sks-edit Integration red superseded by green
  feat/audit-folder merge.
- 2026-12-03: helm-charts Release Charts red on main push 12-02
  self-recovered (workflow_dispatch re-runs green).
- 2026-12-03: console Merge Queue pr-3117 3x red cleared — green on
  re-pushed sha.
- 2026-12-03: Flux fully clean: 77 kustomizations + 18 helmreleases
  Ready, only apps-shana suspended (deliberate).
- 2026-12-03: Dependabot backlogs already repo-tracked: algorithm#132
  (vite/vitest), websites#502 (joi/follow-redirects rollup) + #487
  (seroval) — check owning-repo issues before filing CVE rollups.
- 2026-12-03: immich TargetDown (#3618) not firing at 12-03 read; verify
  resolved next sweep.
- 2026-12-04: multus v4.3.008-config FailedMount events were the rke2
  1.36 transition: chart v4.3.118 configmap live, ds 8/8 Ready — the
  parked #1729 multus concern is moot for multus itself.
- 2026-12-04: NodeLocalDNSForwardHealthcheckFailing nemishi cleared;
  kushira NodeMemoryHighUtilization (12-03 carry-over) not firing at
  12-04 read.

## Still-untracked carry-over (file when cap frees)

- hakurei dependabot alert #7: grid CVE-2026-42199 medium (created
  11-30), still open — NOT covered by hakurei#422 (rustls-only rollup,
  verified).
- websites dependabot #392 http-proxy-middleware (created 12-02, not in
  websites#502/#487 rollups).
- algorithm dependabot #39-41 launch-editor trio (algorithm#132 covers
  vite/vitest only — verify before filing).
- PodErrorLogBurst + TooManyLogs (vlagent/vmagent) class active since
  Nov 17; #3056 closed was a different root cause (blocky DNSSEC).
- 10 declared hostnames NO_RESPONSE from automata (apex i., matrix-*
  bridge aliases x8, receivers.flux) — classify ACL-vs-down before
  filing; evidence for #3149.
- forgejo.i.shikanime.studio security headers: HSTS RESOLVED 2026-12-02
  (manifests#3607, fleet sweep 67/67 public hosts serve
  `max-age=31536000`, TLS 1.1 rejected, no wildcard catch-all). CSP/XFO
  still absent if a sweep wants them — re-verify before filing (header
  findings rot).

## Gap candidates not yet filed

- No surface watches workload restart pressure itself: forgejo-0 652
  restarts, longhorn engine-image-ei 912/428 restarts on minish/fushi —
  invisible while pods stay Running; read = restartCount delta per pod
  between sweeps.
- No surface watches cross-cluster remote-write attribution: shana
  metrics land in nishir unattributed, ghost series poison
  `by(cluster,...)` rules; read = vmselect series API diff of label sets
  vs expected external labels.
- No surface watches scrape model-contract drift: scrape params vs
  declared gateway model ids (llama-cpp 8b/4b class); read = diff
  VMServiceScrape params.model against aigatewayroute
  modelNameOverride.

## SDLC efficiency baselines + trackers

- 2026-12-01 baselines: census labs 147i/31p, studio 44i/7p; untriaged 1
  (tsgw#120 labels+assignee); human review med labs 0.007d p90 0.50d,
  studio p90 10.8d (n=12); bot merge p90 labs 12.1d (WORSENED from 2.05
  — renovate gate pile); residue 3; stalls 12; stale 47.
- Filed 2026-12-01 (cap 3/3): #3576 stale branches 47 (manifests 8 heads
  up to 1914 behind; 12-repo docs/sks-doc-backfill residue @11.5d),
  #3577 stalls 12 (machines#1583/#1656 hermes-agent pair dup, actions#259
  99d), #3578 residue 3 (machines#1655, manifests#3472, skills#555).
- Nov trackers #3244/#3245/#3246 all closed COMPLETED by operator (Nov
  12-17) — gaps recurred after closure; recurrence after tracker closure
  is the norm on this surface, re-measure fresh each run, never assume
  closed=clean.
- Carry-over: untriaged tsgw#120; studio human review p90 10.8d on n=12
  (one outlier, median fine).
- Scope baseline: `gh repo list` labs = 97 repos total after archived
  filter (2026-12-04).
