---
name: sks-audit
description:
  "Use when auditing fleet or org health: security alerts, redteam, CI
  failures, alerting, Flux readiness, k8s events, SDLC efficiency, source-code
  audits — dedup, file findings, fastlane fixes."
version: 1.2.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - audit
      - triage
      - security
      - github
      - kubernetes
      - flux
      - monitoring
    related_skills:
      - sks-issue
      - sks-fastlane
      - sks-adversarial
      - sks-async
      - sks-maintenance
      - sks-context
      - sks-audit-github-security
      - sks-audit-redteam
      - sks-audit-ci-failures
      - sks-audit-alertmanager
      - sks-audit-flux
      - sks-audit-kubernetes-events
      - sks-audit-fleet-host-health
      - sks-audit-sdlc-efficiency
      - sks-audit-security
      - sks-audit-resource-efficiency
      - tailscale-k8s-egress
platforms:
  - linux
  - macos
  - windows
---

# Audit

Read a fleet or org surface, dedup against the filing repo, file uncovered
findings as issues, and fastlane small fixes. Read-only posture: an audit
never closes, dismisses, silences, acks, resolves, or re-triggers anything
— resolution is an operator decision.

Org targets (orgs in scope, filing repos, cluster context, endpoints) live
in `references/shikanime.md`; read it before the first sweep and when a
target moved. The fleet ledger — known flappers and standing gap
candidates — lives in `references/findings-ledger.md`; read it before
dedup. Live per-sweep findings and resolutions go to the operational
state dir, never into the catalogued ledger.

## Procedure

1. **Read the surface section**, including its pitfalls and fastlane
   scope. Deepen a read you cannot trust, or a path the feeds do not
   model, in a disposable sandbox per `sks-adversarial`, fanning out
   independent trials with `sks-async`: promote findings, never the
   sandbox.

2. **Enumerate** with the surface's command and record its listed fields.
   Every section names its completion check, and a quiet read is not a
   clean surface. A vantage that answers Forbidden or BadRequest on this
   fleet is read from another vantage or declared unreadable — probe once,
   never retry-loop; `references/monitoring-reads.md` lists which proxies are
   dead and what works instead.

3. **Noise-filter conservatively.** Drop a class only when its section
   says so, and record the drop with its reason; an unexplained drop is a
   finding. Crashloops, probe failures, evicted pods, secret-scanning
   alerts, and cluster-level failures keep their item no matter how
   routine they look.

4. **Dedup** against the filing repo and the fleet ledger:
   `gh issue list -R <repo> --state open`, matching on object identity
   (repo+alert, object+reason, namespace/name), never on message text —
   flapping sources re-file every sweep otherwise. Tracked findings are
   listed in the report, never re-filed; known flappers in
   `references/findings-ledger.md` are dropped on sight, not re-verified.

5. **File each new finding** via `sks-issue`, then `sks-issue-triage` for
   labels and assignment. One issue per stable object, updated by later
   runs — never one issue per occurrence. Filing is capped per sweep;
   findings past the cap go on the ledger's carry-over list and are
   re-checked and filed on a later run if still live.

6. **Fastlane small fixes** in the surface's eligible scope through the
   `sks-fastlane` gate, which applies in full. Ineligible or checks
   pending leaves the PR open, never waits.

7. **Note resolutions.** Findings resolved since the last sweep are
   listed and marked resolved in the ledger; the audit closes nothing
   automatically.

8. **Memory loop.** Before reporting: honcho_search this surface's audit
   and honcho_context for recurring context (findings that recur,
   remediations in flight, known flappers), re-verifying the top open
   items instead of rediscovering them. After reporting: honcho_conclude
   one line per durable lesson.

## Surfaces

Each surface has its own skill under `skills/security/` — load it for the
enumerate command, completion check, pitfalls, fastlane scope, and
deep-dive references:

| Surface | Skill |
| --- | --- |
| GitHub security alerts | `sks-audit-github-security` |
| Perimeter redteam | `sks-audit-redteam` |
| CI failures | `sks-audit-ci-failures` |
| Alertmanager alerts | `sks-audit-alertmanager` |
| Flux readiness | `sks-audit-flux` |
| Kubernetes warning events | `sks-audit-kubernetes-events` |
| Fleet host health | `sks-audit-fleet-host-health` |
| SDLC efficiency | `sks-audit-sdlc-efficiency` |
| Source-code security audit | `sks-audit-security` |
| Resource efficiency | `sks-audit-resource-efficiency` |

## Fleet runtime

- Never pin a proxy into a script or cron without a liveness check: the
  legacy `HTTP(S)_PROXY=http://127.0.0.1:8899` DoH/pin bridge is retired
  — strip `:8899` pins on sight and run bare (a `NO_PROXY` var alone is
  harmless). With any proxy env set, kubectl against `*.ts.net` dies
  with a misleading `no A record for …ts.net` unless
  `NO_PROXY="127.0.0.1,localhost,.ts.net,100.64.0.0/10"`. If egress or
  DNS actually dies, diagnose the resolver leg node-side per
  `tailscale-k8s-egress` — do not resurrect scratch proxies.
- Alertmanager and vmselect reads through the kubectl svc-proxy are dead
  on this fleet (`services/proxy` Forbidden, `:8481` proxy BadRequest);
  org-level `/orgs/<org>/<type>/alerts` endpoints 404 with the current
  token — sweep per repo instead. Working vantages and fallbacks:
  `references/monitoring-reads.md`.
- Sweep-script and `gh` CLI traps (silent zero-sweeps, JSON shapes, cron
  approval blocks, secret scrubbing) and stale-branch remediation
  mechanics: `references/sweep-script-pitfalls.md`.

## Verification

```bash
gh issue list -R <repo> --state open --search "<object identity>"
```

Report states: surface(s) read, findings found, drops with reasons,
issues filed (links), PRs left open, resolutions since last sweep, top
open items re-verified. The ledger is updated in the same run: new tracked
findings, confirmed resolutions, and carry-over.

## See also

- `sks-issue` — issue body shape for filed findings.
- `sks-fastlane` — the full eligibility gate referenced by step 6.
- `sks-adversarial` — disposable sandbox for uncertain reads (step 1).
- `sks-maintenance` (`references/renovate.md`) — owns renovate PR checks;
  the CI surface drops them.
- `tailscale-k8s-egress` — node-side resolver diagnosis when egress or
  DNS dies.
