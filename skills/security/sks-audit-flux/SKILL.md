---
name: sks-audit-flux
description:
  "Use when auditing Flux readiness across clusters: kustomization, HelmRelease, and GitRepository sync state."
version: 0.1.1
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

# Flux readiness

`kubectl get kustomizations.kustomize.toolkit.fluxcd.io -A -o json` and
`kubectl get helmreleases.helm.toolkit.fluxcd.io -A -o json`; list every
object whose Ready condition is False with message and source revision.
Deliberately suspended objects are reported separately, never counted as
failures, never touched, resumed or annotated. Fastlane scope: image pin,
timeout, single-overlay manifest patch.

Completion check: every Ready=False object has a recorded line. Pitfalls: a
Ready=True object with stale `lastAttemptedRevision` is not healthy, so read
conditions rather than the summary column; a bare `kubectl get flux` noun
errors, so use the CRD plural or the flux CLI's server-side print; fastlane
patches target the source overlay, never rendered output.

Deep-dive commands: read `references/flux.md` when auditing Flux
Kustomization readiness.
