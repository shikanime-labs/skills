---
name: sks-audit-redteam
description:
  "Use when running the read-only perimeter redteam: public endpoints, Envoy routes, TLS posture, registries, and the GitHub attack surface."
version: 0.1.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - audit
    related_skills:
      - sks-audit
      - sks-issue
      - sks-fastlane
platforms:
  - linux
  - macos
  - windows
---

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

Deep-dive commands: read `references/redteam.md` when classifying a route or
port as exposed.
