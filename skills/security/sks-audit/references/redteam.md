# Perimeter redteam

Depth-1 clone of the fleet manifests for public endpoints, Envoy Gateway
routes and TLS hostnames, plus open TCP surfaces, exposed dashboards,
container registries, and the GitHub attack surface (branch protection, CI
secrets, webhooks). Probes are read-only: `openssl s_client` for TLS posture,
`curl -sI` for headers, auth-bypass checks, anonymous API access, registry
tag listability. Record command and output excerpt per finding; a finding
whose only proof is a tool's claim is re-verified by hand before filing.
Read-only: never exploit past proof, never modify or delete anything, and
never touch secrets. Fastlane scope: header addition, rate limit,
cipher policy.

Completion check: every declared public hostname has a probe result.
Pitfalls: a bare `000` on an mTLS-gated endpoint is the gateway working,
never a finding; HEAD hides body-level leaks, so follow a passing header
check with a ranged GET; header findings rot fast, so re-check the exact
route and port before re-filing; a repo can read as exposed because its
classic protection endpoint 404s while rulesets still protect it; stopping at
CVE or advisory absence is blind, not clean — audit the sweep's own path.

Deep-dive commands: the deep-dive section below covers classifying a route or
port as exposed.

## Perimeter Redteam (deep dive)

- Orgs: `shikanime-labs` and `shikanime-studio`.
- Perimeter source: depth-1 clone of
  `https://github.com/shikanime-labs/manifests` — public endpoints, Envoy
  Gateway routes, TLS hostnames.
- Filing repo for findings: `shikanime-labs/manifests`; assignee
  `yorha-operator` where eligible — always (participation role).
- Fleet: nishir (KubeVirt VMs behind Envoy Gateway); tailnet hostnames under
  `*.i.shikanime.studio`.
- mTLS-gated inference endpoints return curl `000` by design — that is the
  gateway rejecting an unauthenticated client, never a finding.
- Fastlane merge mechanics and receipt comment are `sks-fastlane`'s.
- Cross-reference GitHub-side alerts with the security-alerts surface of
  `sks-audit` before filing; already-tracked findings are listed, not
  re-filed.
