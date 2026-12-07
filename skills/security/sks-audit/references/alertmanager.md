# Alertmanager alerts

`curl -s <alertmanager>/api/v2/alerts`, parsed with python3; record
alertname, labels, annotations and startsAt, filtering on
`status.state == "active"` because the API also returns recently-resolved
alerts. Fastlane scope: values bump, threshold.

Completion check: every active alert has a recorded line. Pitfalls: Grafana's
HTTP API is a different surface — when it is OIDC-only with no API-key path,
read the vm* APIs instead, never scraping dashboards.

Deep-dive commands: read `references/alertmanager/alertmanager.md` when querying
Alertmanager alerts for the org. The closure-regression read — matching
recently closed tracking issues against active alerts — lives there too;
run it whenever the audit enumerates alerts.
