# Reachability

`references/reachability/scripts/sweep-reachability.py`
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

Deep-dive commands: read `references/reachability/reachability.md` when
investigating a finding, filing, or running the synthetic
classification eval.
