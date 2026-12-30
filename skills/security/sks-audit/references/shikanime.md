# Shikanime Audit Targets

Common org rules: `sks-harness` → `references/shikanime.md`.

- Fleet cluster: nishir (KubeVirt VMs behind Envoy Gateway); tailnet
  hostnames under `*.i.shikanime.studio`.
- Kubectl context `automata` on the VM host, credentials from the projected
  service-account volume at `/var/run/secrets/kubernetes.io/serviceaccount`.
- Workstation-side reads go through
  `kubectl get --raw <svc-http:port:port/proxy/...>` — but the
  `services/proxy` and `:8481` proxies are Forbidden/BadRequest for the
  automata SA, a per-identity verdict: a `BadRequest` is a suspect
  expression until `up` answers on that route. Working vantages are in
  `monitoring-reads.md`.
- Fastlane merge mechanics and receipt comment live in
  `sks-land` `references/fastlane.md`.

Per-surface targets live in the sibling reference named by the surface
section (`github.md`, `redteam.md`, `ci-failures.md`,
`alertmanager.md`, `flux.md`, `kubernetes-events.md`,
`sdlc-efficiency.md`).

SDLC efficiency surface targets: proposal issues file in
`shikanime-labs/manifests`; bot identities split out of latency rows are
`app/renovate` (the Renovate author login — NOT `renovate[bot]`),
`dependabot[bot]`, and `yorha-automata`; `yorha-operator` stays in the
human row.
