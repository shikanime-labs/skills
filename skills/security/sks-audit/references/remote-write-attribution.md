# Remote-Write Attribution

`scripts/sweep-remote-write-attribution.py` implements the surface; run it with
the fleet kubeconfig and `GH_TOKEN` set. Read: the vmselect series API
(`/select/0/prometheus/api/v1/series`) on the podIP direct route (the `kubectl
--raw`/svc proxies are Forbidden/BadRequest for automata), plus live vmagent pod
args for the in-cluster `-remoteWrite.url`. Enumerate legs from those live
reads, never from git config: `inlineRelabelConfig` under `remoteWrite` can
render inert via Flux, so the decidable evidence is the label set a series
actually arrived with. For every leg — nishir in-cluster, the nishir host
vmagent, shana, workstation, darwin, and any future leg the label sets reveal —
diff the observed series against the leg's expected external `cluster` label and
print one verdict per leg:

- `attributed` — series present, every one carries the expected label
- `unattributed` — series present under the leg's identity without it
- `partial` — some jobs of the leg stamp it, others do not
- `silent` — configured leg, zero series delivered (never attributed)
- `home` — the nishir in-cluster leg, which requires no cluster label

A series arriving without its owning leg's attribution is a finding. A series
with neither `prometheus` nor `cluster` is a ghost: the census reads the full
`up` label sets, because a selector like `up{cluster="shana"}` reading empty is
misattribution-shaped silence, not health. The naive global scan is not
decidable fleet-wide — legitimate host jobs and recording rules carry no
attribution labels — so every series is judged against its own leg. Dedup on leg
or ghost job identity; findings print to stdout (cron delivers) and a manual run
files one comment per new identity on shikanime-labs/manifests#3678. State
snapshot at `remote-write-attribution-sweep-state.json` under the state dir
(`HERMES_TRIAGE_STATE_DIR` or `$HERMES_HOME/triage-state`) carries the filed
identities and the last per-leg verdicts.

Completion check: every enumerated leg carries a recorded verdict — `sweep: N
legs enumerated` where N covers the whole leg table plus any leg the live label
sets reveal, not just the flagged subset.

The sweep holds read-only posture. The synthetic eval pushes one dedicated
metric, `sks_audit_attribution_probe`, without a cluster label through the in-
cluster vminsert import route from a `kube-system` probe pod (automata may
create pods in `kube-system`), asserts the probe leg is flagged, deletes the
probe, and re-runs the census without the probe series to prove the leg clears.

Deep-dive commands: the deep-dive section below covers investigating a finding,
filing, and the synthetic-reproduction eval.

## Remote-Write Attribution (deep dive)

- Fleet cluster: nishir, kubeconfig at
  the agent-home fleet kubeconfig (`kubeconfig-nishir`) (RBAC read-mostly: pod
  reads cluster-wide yes; secrets and operator CRs Forbidden; `pods/portforward`
  and `pods/exec` in `monitoring-system` Forbidden; pod create/delete plus exec
  in `kube-system` allowed).
- Filing target: shikanime-labs/manifests#3678 while it stays open; a
  closed issue routes each new identity to a fresh issue referencing it. The
  manifests issue tracks this surface's own closure; the sweep files findings
  there, it never closes anything.
- State snapshot:
  `…/triage-state/remote-write-attribution-sweep-state.json` holds
  `filed_identities`, `leg_verdicts`, and `last_run`; a missing or empty file
  means first run.
- Census read: vmselect podIP `:8481` direct
  (`kubectl get pods -n monitoring-system`, name prefix `vmselect-`,
  `.status.podIP`) — reachable from automata without auth, measured 2026-12-07.
  The `kubectl get --raw` svc/pod proxy and `services/proxy` are
  BadRequest/Forbidden for automata (see `sks-audit` monitoring reads); do not
  retry-loop them. A `BadRequest` is a suspect expression until `up` answers
  on that route and identity. The vmauth select route answers 401 without
  auth from automata.
- Legs are enumerated from live reads, not git: the vmagent pod args
  (`-remoteWrite.url`) prove the in-cluster leg's ingest target, and the series
  API label sets (`cluster` values, `prometheus` values per job) prove which
  legs have delivered. `inlineRelabelConfig` under `remoteWrite` can render
  inert via Flux, so a leg whose git config stamps `cluster=shana` but whose
  series arrive without it is `unattributed` — the census trusts arrived labels
  only.
- Expected legs (expectation table, re-derive live each sweep): nishir
  in-cluster vmagent (home, expects no `cluster` label; series carry
  `prometheus="monitoring-system/vmks-victoria-metrics-k8s-stack"`), nishir host
  vmagent (expects `cluster=nishir`; jobs `comin` and `node-exporter` stamp it,
  `kube-etcd` and `kube-proxy` land with neither `cluster` nor `prometheus` — a
  standing `partial` verdict), shana in-cluster (expects `cluster=shana`),
  workstation host (expects `cluster=workstation`), darwin host (expects
  `cluster=darwin`; its config stamps no cluster label at all). Baseline
  measured 2026-12-07: `label/cluster/values` = `["nishir"]`, 249 `up` series
  (225 prometheus-bearing in-cluster, 18 host-attributed, 6 host-unattributed),
  zero foreign series — every foreign leg reads `silent`, which is not
  `attributed`.
- Ghost predicate: an `up` series with neither `prometheus` nor
  `cluster` whose job is not a known host-leg job. The predicate is per-leg by
  necessity: `up{prometheus=""}`-style global scans hit the legitimate
  unattributed host jobs and unattributed recording rules (e.g.
  `node_namespace_pod:kube_pod_info:`), so a global no-attribution scan files
  false findings forever. A selector reading empty (`up{cluster="shana"}`)
  proves absence of attributed series only; the label-set census over all `up`
  series is the decidable read.
- Ingest route for the synthetic eval: the in-cluster vminsert service
  (`vminsert-…-stack.monitoring-system.svc.cluster.local:8480`) accepts `POST
  /insert/0/prometheus/api/v1/import` unauthenticated from inside the cluster
  (the vmauth edge maps the same path for its unauthorized user). Push format is
  JSON lines, `{"metric":{"__name__":…,"job":"<probe>"},"values":[1]}` — omit
  `timestamps` (measured 2026-12-07: explicit-timestamp lines did not surface; a
  text exposition line is rejected by the JSON import parser and lands only as
  an error in the vminsert log). A `204` answer does not prove storage; the
  census read-back does.
- Series API windows: `/series` accepts `start`/`end` in epoch
  seconds, but measured 2026-12-07 a series whose samples land inside the window
  still appears for windows ending before its first sample once the store has
  indexed it — the window bounds the read, it does not prove age-out. Real age-
  out follows the store's retention once the push stops; the eval proves the
  clear shape by running the same census code path over a series set with the
  probe series absent (expecting `leg: probe verdict: silent`), after deleting
  the probe pod. Do not assert a windowed clear live.
- Synthetic-reproduction eval (vehicle A, manifests#3678 option 1):
  run the staged fixture eval per `sks-review`
  `references/toolchain.md`; it spawns a `pz-probe-*` pod
  in `kube-system` (`rancher/hardened-flannel:v0.28.9-build20260819`), pushes
  the probe metric without a cluster label through the ingest route, asserts the
  census flags the probe leg end to end (live series read, sweep verdict,
  finding identity), deletes the probe, and asserts the same census code path
  over a series set without the probe series carries no probe finding. The
  metric name is dedicated: no alert rule selects it, and the write is a single
  sample.
- Fleet probe hygiene: every spawned probe pod is deleted in the
  eval's EXIT trap; verify zero `pz-probe` leftovers (`kubectl get pods -A |
  grep pz-probe`) after any manual run.
