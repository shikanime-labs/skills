# Workload Auth Failures

`scripts/sweep-auth-failures.py` implements the
surface; run it with the fleet kubeconfig and `GH_TOKEN` set. Read: `kubectl get
pods -A -o json`, build a per-container restartCount map, and diff it against
the previous run's state snapshot (default path in `references/workload-
auth/scripts/sweep-auth-failures.py`; first run records the baseline and files
nothing). For every container whose delta is non-zero, grep `kubectl logs <pod>
-n <ns> -c <container> --previous` for the phrase-anchored marker set —
`Unauthorized|image pull access denied|authentication required|no basic auth
credentials|x509|certificate signed by unknown authority`. Bare `401`/`403`
numerals are forbidden markers: as substrings they hit UUIDs, klog timestamps
and byte counts in ordinary logs — measured 10/20 false positives at refine
time. Dedup on namespace plus workload identity (pod name with its hash suffix
stripped), and file one comment per new identity on shikanime-
labs/manifests#3628 (a new issue referencing #3628 if it is closed); the
snapshot is updated at the end of every run. Findings surface a class the
phase/restart-based surfaces miss by construction: pods oscillating Running with
auth-failing containers emit no Warning events.

Completion check: every non-zero restart delta carries a marker verdict, and
the snapshot file reflects the run.

Deep-dive commands: read `references/workload-auth.md` when
investigating a finding, filing, or running the synthetic-reproduction eval.

## Workload Auth

- Fleet cluster: nishir, kubeconfig under the agent home
  (`kubeconfig-nishir`; RBAC read-mostly: pod reads
  and logs yes cluster-wide; pod create/delete in `default` is Forbidden,
  in `kube-system` allowed).
- Filing target: shikanime-labs/manifests#3628 while it stays open; a
  closed issue routes each new identity to a fresh issue referencing it.
- State snapshot (default path in `scripts/sweep-auth-failures.py`)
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
- Synthetic-reproduction eval (vehicle A): follow the staged
  fixture procedure in `sks-review` `references/toolchain.md`; it
  creates a marker-logging exit pod plus a crash-looping pod in
  `kube-system` (delete them after), then asserts the delta
  detection, previous-log grep, dedup identity, and finding text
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

## Scheduled Sweep Wrapper

The daily cadence ran as a Hermes `no_agent` cron whose wrapper script
owns deployment, not audit logic (the generic silent-when-green recipe
is `sks-sweep` `references/sweep-scripting.md`):

- Resolve the interpreter at run time: read the launcher with
  `readlink -f "$(command -v hermes)"`, grep its `HERMES_PYTHON=` export,
  fall back to `python3` when absent — a hardcoded store path dies at the
  next rebuild.
- Refresh the checkout in the wrapper: `git -C <skills checkout> fetch
  origin main` then `reset --hard origin/main` before every run, so the
  sweep follows the landed catalog instead of a stale tree.
- Export `KUBECONFIG` (fleet `kubeconfig-nishir` under the agent home)
  before exec; the sweep itself never guesses cluster context.
- Silent when green: exit with empty stdout so the runner delivers
  nothing on a clean cluster — printing a "findings: 0" line turns every
  quiet day into a delivery (observed on the daily run of Dec 9).
- The wrapper holds no state; the sweep's own snapshot file is the only
  cross-run memory. Deleting a wrapper never loses sweep history.
