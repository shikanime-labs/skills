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

## Alertmanager Alerts (deep dive)

## Endpoints and scope

- Orgs: `shikanime-labs` and `shikanime-studio`.
- Filing repo for fleet alerts: `shikanime-labs/manifests`.
- Fleet cluster: nishir. Workstation-side reads go through
  `kubectl get --raw <svc-http:port:port/proxy/...>`.
- Alertmanager (pod network, no auth from inside the cluster):
  `http://vmalertmanager-vmks-victoria-metrics-k8s-stack.monitoring-system.svc:9093/api/v2/alerts`.
- vmalert rules `:8080/api/v1/rules`; vmselect `:8481`.
- Grafana HTTP API is OIDC-only (login form disabled, no API-key path): read
  the vm* APIs, never Grafana's.
- Assignee for filed issues: `yorha-operator` where eligible — always
  (participation role).
- Fastlane merge mechanics and receipt comment are `sks-fastlane`'s; the
  manifests repo adds a `Signed-off-by: <committer-name>
  <committer-email>` trailer to commit envelopes.

## Closure regression read

Match recently closed tracking issues against active alerts so a closed
issue whose alert still fires surfaces as a regression.

- Window: issues in the filing repo closed in the last 14 days.
- Linkage: match alertname in the issue title or body. When the alert
  carries object labels — node, instance, daemonset, pod,
  persistentvolumeclaim — require one of them to hit the issue text
  too. Skip alerts with no object labels unless their alertname sits in
  the issue title: context mentions of label-less alerts such as
  Watchdog false-positive without this gate.
- Window rule: the alert's firing window overlaps or postdates the
  issue's `closedAt`.
- Emit one regression line per closed-issue/active-alert pair, verified
  against the live alerts API. Report as a comment on the closed issue;
  never reopen automatically.
- Vantage: pods/exec in `monitoring-system` is Forbidden for the sweep
  identity — read the alerts API through node SSH and
  `kubectl get --raw` against the service proxy from there.

Baseline exemplar: manifests issue 3395 and 3524 vs KubeDaemonSetRolloutStuck
`daemonset=rke2-canal` — the alert started firing 29 minutes after
issue 3395 closed quoting a fleet-wide heal.
