---
name: sks-audit-kubernetes-events
description:
  "Use when harvesting Kubernetes warning events cluster-wide: record namespace, name, reason, and count per object."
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

# Kubernetes warning events

`kubectl get events -A --field-selector type=Warning -o json`, parsed with
python3; group by involvedObject kind, namespace, name and reason, recording
count, lastTimestamp and a one-line message per group. Filter client-side
because a second server-side selector silently drops events on some API
servers. Fastlane scope: probe timing, resource requests.

Completion check: every warning group has a line. Pitfalls: events expire
(~1h), so a quiet read is not a healthy cluster — cross-check CrashLoopBackOff
pods and restart counts before reporting clean; aggregated counts reset when
the event object rotates, so `count` is current pressure rather than lifetime
totals; cluster-level failures (node down, storage recovery, volume trouble)
are issue-only, never a PR from an audit run.

Deep-dive commands: read `references/kubernetes-events.md` when harvesting
warning events fleet-wide.
