---
name: sks-audit-alertmanager
description:
  "Use when auditing active Alertmanager alerts: enumerate alertname, labels, annotations with state==active."
version: 0.2.1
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

# Alertmanager alerts

`curl -s <alertmanager>/api/v2/alerts`, parsed with python3; record
alertname, labels, annotations and startsAt, filtering on
`status.state == "active"` because the API also returns recently-resolved
alerts. Fastlane scope: values bump, threshold.

Completion check: every active alert has a recorded line. Pitfalls: Grafana's
HTTP API is a different surface — when it is OIDC-only with no API-key path,
read the vm* APIs instead, never scraping dashboards.

Deep-dive commands: read `references/alertmanager.md` when querying
Alertmanager alerts for the org. The closure-regression read — matching
recently closed tracking issues against active alerts — lives there too;
run it whenever the audit enumerates alerts.
