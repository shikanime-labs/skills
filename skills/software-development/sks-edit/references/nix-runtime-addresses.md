# Runtime-Assigned Addresses and systemd-Resolved Coupling

Deep-dive behind the SKILL.md pitfall "never hardcode a runtime-assigned
address into a host or fleet profile".

## Prefer framework-guaranteed addresses

Never hardcode a runtime-assigned address (ClusterIP, pod IP) into a host
or fleet profile — the operator rejects such PRs outright. Fix at the root
in the repo that owns the mechanism (the knix host module, not a machines
band-aid), preferring addresses the framework itself guarantees:

- loopback for hostNetwork DaemonSet metrics — node-local-dns serves its
  coredns-compatible metrics on `127.0.0.1:9253`;
- a chart-documented link-local constant, exposed as an overridable option
  default.

## When the alternative is a resolved route-domain binding

When the alternative is a systemd-resolved route-domain binding
(`~svc.cluster.local` to the node-local address), flag the coupling in the
PR:

- a global `DNS=` also serves non-route queries when links carry no DNS, so
  host DNS then rides the cluster forwarding chain (bad for roaming hosts);
- adding a public secondary to the global list breaks route-domain affinity
  (the public NXDOMAIN wins over node-cache's answer).

Prove reachability live on a real host — an ssh probe, or a
`/run/systemd/resolved.conf.d` drop-in test that you remove afterwards —
before proposing either shape.
