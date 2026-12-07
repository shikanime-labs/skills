# Reachability

`scripts/sweep-reachability.py`
implements the surface; run it from automata (the
`daily-fleet-health-audit` vantage) with the fleet
kubeconfig and `GH_TOKEN` set. Read: hostnames from
`kubectl get httproutes.gateway.networking.k8s.io -A -o json`
(`spec.hostnames`, deduped) and LB addresses from
`kubectl get svc -n envoy-gateway-system -o json`
(`status.loadBalancer.ingress[*].ip`), plus `tailscale status --json`
for the prober netmap. Probe `https://<host>/` with python ssl/urllib
(10s timeout, unverified context for reachability only) and print one
tab-separated line per hostname: hostname, resolved IP, HTTP code,
classification, detail.

Every bare `000` is classified before filing. The four classes are
`no-dns` (hostname does not resolve), `acl-blocked` (resolved IP is an
envoy LB address absent from the prober netmap), `peer-offline` (peer
present in the netmap, offline), and `timeout` (netmap-present, online
peer, TCP dead). An HTTP response of any code is `ok` and never files.
Only `timeout` on a netmap-present, online peer files an issue in
shikanime-labs/manifests; `acl-blocked` prints as a vantage gap and
never files an outage. A timeout resolving to the prober's own
tailscale IP is a self-probe artifact and only observes.

Dedup on hostname in the issue title:
`gh issue list -R shikanime-labs/manifests --state open --search
"<hostname> in:title"`. One issue per hostname, updated by later runs.
Cadence is the existing `daily-fleet-health-audit` cron; no new
scheduler.

Completion check: every declared hostname has exactly one classified
probe result line — `sweep: N hostnames enumerated` where N covers the
whole declared surface, not just the flagged subset.

Deep-dive commands: read `references/reachability.md` when
investigating a finding, filing, or running the synthetic
classification eval.

## Reachability (deep dive)

- Fleet cluster: nishir, kubeconfig under the agent home
  (`kubeconfig-nishir`).
- Filing repo: shikanime-labs/manifests. Dedup key is the hostname in
  the issue title; the sweep files `timeout` findings only and never
  closes anything.
- Cadence: the existing `daily-fleet-health-audit` cron on automata.
  No new scheduler; issues are the ledger, no sweep-state file.
- Enumerate hostnames from every HTTPRoute `spec.hostnames` (deduped)
  and LB addresses from `envoy-gateway-system` services
  (`status.loadBalancer.ingress[*].ip`). The LB map resolves a
  `100.x` peer by service name (tailscale-operator proxy node), so a
  timeout classifies against the peer that actually serves the route.
- Classification, in order: HTTP response (any code) is `ok`;
  unresolvable hostname is `no-dns`; resolved IP in the netmap and
  offline is `peer-offline`; resolved IP in the netmap and online
  with a dead TCP probe is `timeout`; resolved IP an LB address
  absent from the netmap is `acl-blocked`. A timeout resolving to
  the prober's own tailscale IP is a self-probe observation, never a
  finding.
- The `*-gateway.<tailnet-domain>` route aliases are one
  config-hygiene finding, not N outages: the `tailscale.com/hostname`
  annotation on the envoy LB services registers proxy nodes under a
  different name, so those hostnames probe `no-dns` until the routes
  or the annotation are fixed. Record them as `no-dns`; do not file
  per-alias issues.
- An `Errno 101 Network is unreachable` against an in-cluster
  ClusterIP (10.x / 10.244.x) classifies `peer-offline`: the
  prober-side route to that subnet is absent, so no outage is filed
  on it. A vantage holding the route re-probes it.
- `acl-blocked` is a vantage gap, never an outage. On 2026-10-26 the
  ungranted set was longhorn, immich, jellyfin, qbittorrent, radarr,
  seerr, sonarr, vaultwarden, llama-cpp, copyparty
  (100.114.9.70 etc. probe `no matching peer` via
  `tailscale ping`). The tailnet grant since landed in part
  (vaultwarden joined the netmap) while most of that set still probes
  `acl-blocked` from automata; close the remainder in
  shikanime-labs/tailnet `policy.hujson` with a matching `tests`
  entry before trusting `timeout` verdicts on those hosts.
- Control pair (2026-10-26): `bazarr.i` (granted to `tag:machine`)
  answers `401`; `radarr.i` (not granted) times out. A naive
  `000 = finding` rule filed 36 issues and caught zero real outages.
- Probe from automata only. In-cluster blackbox probes hit the envoy
  ClusterIP and skip the tailscale-proxy hop where the motivating
  failure sits, so they cannot substitute for this surface.
- No gateway enforces client-certificate validation
  (`kubectl get gateway -A -o json | grep -c clientValidation` is 0);
  `BackendTLSPolicy` objects are backend-side and invisible to an
  external probe. There is no mTLS exclusion class.
- Record per probe: hostname, resolved IP, HTTP code, classification.
  One classified line per declared hostname is the completion check.
- Synthetic classification eval (vehicle A): follow the staged
  fixture procedure in `sks-review` `references/toolchain.md`; it
  asserts the four-class taxonomy against fixture netmaps and
  confirms `acl-blocked` hosts never file, using
  `--dry-run` so nothing is created on GitHub.
