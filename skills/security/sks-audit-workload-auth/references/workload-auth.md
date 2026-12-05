# Workload Auth

- Fleet cluster: nishir, kubeconfig at
  `/var/lib/hermes/.hermes/kubeconfig-nishir` (RBAC read-mostly: pod reads
  and logs yes cluster-wide; pod create/delete in `default` is Forbidden,
  in `kube-system` allowed).
- Filing target: shikanime-labs/manifests#3628 while it stays open; a
  closed issue routes each new identity to a fresh issue referencing it.
- State snapshot: `/var/lib/hermes/.hermes/triage-state/auth-sweep-state.json`
  holds `restart_counts` (namespace/pod/container map), `filed_identities`,
  and `baseline_recorded`; a missing or empty file means first run.
- Marker grep, exactly:
  `grep -iE 'Unauthorized|image pull access denied|authentication required|`
  `no basic auth credentials|x509|certificate signed by unknown authority'`.
  Phrase-anchored only; the bare-numeral variant was measured at refine time
  at 10/20 false positives (Flux reconcile UUIDs, klog timestamps, etcd byte
  counts, envoy probe `response_code` fields).
- Dedup key: namespace + workload name with the hash suffix stripped
  (`node-feature-discovery-worker-4vqs7` and `-9xk2p` are one identity;
  `coredns-abc123` vs `coredns-xyz789` collapse, distinct deployments never
  do — the suffix candidate must contain a digit and be short).
- Filing text, one comment per identity: conclusion first, then pod
  identity, exit reason, marker line, detection timestamp.
- NFD worker on fushi precedent: 764 `Unauthorized` exits invisible to the
  events and phase-based surfaces, see shikanime-labs/manifests#3481; root
  cause was host clock skew, remediation is host-side.
- Synthetic-reproduction eval (vehicle A): run
  `evals/run-eval.sh`; it creates a marker-logging exit pod plus a
  crash-looping pod in `kube-system` (delete them after), then asserts the
  delta detection, previous-log grep, dedup identity, and finding text
  against the sweep stages.
- `kubectl logs` has no all-namespaces flag: always pass `-n <ns> -c
  <container> --previous`; `--previous` errors on containers that never
  restarted, which the sweep treats as no marker.
- Previous-container logs are not instantly available: right after a restart
  the API serves "unable to retrieve container logs" for roughly 5-10
  seconds until rotation settles — wait before treating it as missing.
- Previous-container log windows are short: pods whose restart is recent but
  not current (CrashLoopBackOff churn, instant-exit containers) lose the
  previous instance entirely ("previous terminated container ... not
  found"), while pods stable since a days-old restart still serve it. A
  quiet grep is not a clean cluster for the same reason events expire.
- Instant-restart crashers cannot be audited in place; a synthetic
  reproduction keeps the marker instance retrievable by flag-filing on the
  container filesystem (instance 1 logs and exits, instance 2 sleeps) and
  asserts the grep stage directly against `kubectl logs --previous`.
