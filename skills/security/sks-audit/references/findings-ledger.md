# Findings Ledger

Dedup ledger for the fleet sweep: known-flapping objects and standing gap
candidates. Read before filing; never re-file an entry here on sight.
Live per-sweep state (open findings, dated resolutions, filing caps) lives
in the operational state dir, never in this file — a catalogued snapshot of
it goes stale the next day.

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
- `matrix.<tailnet-domain>` pod-network SLO page (#3482).
- VPA admission ErrImagePull on fushi when its resolver times out
  (#3480).
- NFD worker fushi Unauthorized crashloop (#3481).
- Longhorn snapshot jobs failing once then succeeding on the next run —
  KubeJobFailed alerts go stale; watch, do not file unless the failure
  recurs.
- canal calico-node liveness timeouts under IO saturation — one issue per
  node, fold new nodes into the existing tracker instead of filing per
  node.
- tailscaled-autoconnect failed state while the node stays Ready
  (NodeSystemdServiceFailed class) — fold under the node's existing
  tailnet tracker unless the tailnet leg actually drops.

## Standing rules

- Recurrence after tracker closure is the norm on this surface: re-measure
  fresh each run, never assume closed means clean.
- Check the owning repo's open issues before filing a CVE rollup —
  dependabot rollups are usually already tracked per repo.
- Header and TLS findings rot fast: re-verify live before filing.
- A closed issue whose alert still fires is a regression: report it as a
  comment on the closed issue, never as a new issue and never a reopen.
- Renovate major-group downgrades below a migrated schema are forward-only
  fixes: rollback re-triggers the refusal, so pin the floor instead.

## Gap candidates not yet filed

- No surface watches workload restart pressure itself: pods with hundreds
  of restarts stay invisible while they remain Running; read =
  restartCount delta per pod between sweeps.
- No surface watches cross-cluster remote-write attribution: foreign
  metrics land unattributed and poison `by(cluster,...)` rules; read =
  vmselect series API diff of label sets vs expected external labels.
- No surface watches scrape model-contract drift: scrape params vs
  declared gateway model ids; read = diff VMServiceScrape params.model
  against aigatewayroute modelNameOverride.
