# Monitoring Reads

Vantage points and read paths that work on this fleet, and the ones that
are dead. Probe a dead vantage once, declare it unreadable or switch
vantage — never retry-loop.

## Alertmanager / vmselect

- vmselect `:8481` through `kubectl get --raw` proxy (both `svc` and `pod`
  forms, `http:` prefix or not) returns `Error from server (BadRequest)`
  on this fleet's API server — do not burn retries on PromQL via proxy.
- `kubectl get --raw <url>` takes its URL directly after `--raw`: a flag
  written between them (`--raw -v=8 <url>`) fails client-side with
  `arguments may not be passed when --raw is specified`. A flag placed
  after the URL (`--raw <url> --request-timeout=20s`) or before `--raw`
  parses and sends the request. Nothing is sent on the client-side error,
  so the text is the same for every misplaced flag and names neither a
  server nor a proxy fault.
- Alertmanager `/api/v2/alerts` via kubectl svc-proxy is dead for automata
  since the read+debug-only role change (Dec 2026): `services/proxy` in
  monitoring-system → `Forbidden` for user
  `automata-0.<tailnet-domain>`. Alertmanager reads from automata need
  another vantage or must be declared unreadable.
- vmalert rules `:8080/api/v1/rules` proxy was the old fallback — expect
  the same Forbidden; probe once, don't loop. Rules API shape:
  `{status,data:{groups:[...]}}` — unwrap `data.groups`.
- Working vantages:
  - vmselect PromQL via `kubectl exec` works at
    `http://localhost:8481/select/0/prometheus/api/v1/query` (the
    `vmapi/federate` path 400s); the `kubectl --raw` proxy to `:8481`
    still BadRequests per above.
  - Alertmanager read via `ssh ashira` exec of the vmalertmanager pod
    works (62 alerts at the 2026-12-04 read).

## Org-level security-alert endpoints

- `/orgs/<org>/<type>/alerts` 404s for all three orgs with the
  yorha-operator token (tracked: manifests #3262, #3221).
- Fallback that works: per-repo
  `/repos/<org>/<repo>/<type>/alerts?state=open` — code-scanning and
  secret-scanning mostly 404 per repo too (permissions), dependabot
  answers.
- A full sweep = one script looping repos × types, non-zero rc with
  "Not Found" counted as permission-denied, not zero-alerts.
- Per-repo alert probe outcomes to classify as permission/absence, not
  findings: `no analysis found`, `Advanced Security must be enabled`,
  `not authorized`, `alerts are disabled`.
- Dependabot severity lives in `security_advisory.severity`, NOT
  `dependency.vulnerability.severity` (the latter is None — silent
  all-None sweep).
- `gh api .../dependabot/alerts` 403s print a misleading "needs
  delete_repo scope" line; the real cause is in the JSON body (alerts
  disabled / not authorized) — classify from stdout body, not stderr.

## PromQL and vmagent reads

- vmagent `/api/v1/targets` is one 48MB single-line JSON — json.load
  OOMs/truncates via kubectl exec pipe; parse with
  `tr '{' '\n' | grep '"health":"down"'`.
- A PromQL `*` join whose left side is not aggregated on the join keys
  dies with HTTP 422 from vmselect (many-to-many) — busybox wget has no
  `--content-on-error`, so the error body never prints; aggregate BOTH
  sides (`max(m) by (ns,name) * on(ns,name) group_left(extra) max(o) by
  (ns,name,extra)`) and pass the URL via `kubectl exec -i ... 'cat >
  /tmp/u; wget -qO- "$(cat /tmp/u)"'` to dodge shell quoting.
- `kube_job_owner{owner_kind="CronJob"}` carries `owner_name` — the join
  keys failed Jobs to their CronJob schedule.
- `KubeJobFailed` (`kube_job_failed > 0 for: 15m`) pins to the retained
  failed Job object (kube-state-metrics exports it while the Job exists,
  kept by `failedJobsHistoryLimit`), NOT to `for:` semantics — a
  successor Complete run never clears it; only deleting the failed Job
  does.
