# Shikanime Targets

- Orgs in scope: `shikanime-labs` and `shikanime-studio`.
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
- Assignee for filed issues: `yorha-operator` where eligible — always;
  the assignee role is participation, not machine-routability.
- Fastlane merge mechanics and receipt comment are `sks-fastlane`'s; the
  manifests repo adds a `Signed-off-by: <committer-name>
  <committer-email>` trailer to commit envelopes.

Per-surface targets live in the sibling reference named by the surface
section (`github-security.md`, `redteam.md`, `ci-failures.md`,
`alertmanager.md`, `flux.md`, `kubernetes-events.md`,
`sdlc-efficiency.md`).

SDLC efficiency surface targets: proposal issues file in
`shikanime-labs/manifests`; bot identities split out of latency rows are
`app/renovate` (the Renovate author login — NOT `renovate[bot]`),
`dependabot[bot]`, and `yorha-automata`; `yorha-operator` stays in the
human row.

- Working doctrine: long-term solutions over short-term fixes — fix the root
  cause, never land a tactical patch that accrues debt. No hard SLA
  constraints: correctness and durability outrank turnaround time; take the
  time to do it properly.
