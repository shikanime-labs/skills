# TLS Certificate Expiry

`scripts/sweep-tls-expiry.py` implements the surface; run it with the fleet
kubeconfig and `GH_TOKEN` set. Two reads: in-cluster truth from `kubectl get
certificates.cert-manager.io -A -o json` (per-cert `status.notAfter`, Ready
condition, renewal time), and edge truth from a python-`ssl` probe of every
HTTPRoute hostname — the served leaf's `notAfter` decoded from the handshake
DER, no shell in `scripts/`. Flag a Certificate when `notAfter - now` falls
inside the duration-relative window `max(30 days, 3 x renewBefore)` (operator
decision, manifests#3329) or Ready is not True; flag a hostname whose served
leaf differs from the `notAfter` of the Certificate CR that owns it. The window
covers the full Certificate set with no listener-graph join — a healthy 7-day
internal cert (vpa-webhook, 168h duration, 24h renewBefore) fires only ~3 days
out instead of permanently, because `max(30d, 3 x 24h)` still puts its last week
inside; ACME certs keep the 30-day bar. `*.<tailnet-domain>` hosts are served by
tailscale-operator ACME, invisible to cert-manager, and stay out of scope. Dedup
on hostname+cert-name (cert findings on namespace/name); findings print to
stdout (cron delivers) and a manual run files one comment per new identity on
shikanime-labs/manifests#3329. State snapshot at `tls-expiry-sweep-state.json`
under the state dir (`HERMES_TRIAGE_STATE_DIR` or `$HERMES_HOME/triage-state`)
carries the filed identities and the per-cert `notAfter` map.

Completion check: every Certificate enumerated with a recorded `notAfter` line
and every in-scope declared hostname probed — `sweep: N certificates enumerated,
M hostnames declared, P probed` where N and M cover the whole sets, not just the
flagged subset.

The sweep holds read-mostly posture: the fleet credential is Forbidden on
Certificate reads, so the census runs from the CP-admin vantage (`ssh
root@ashira`, `KUBECONFIG=/etc/rancher/rke2/rke2.yaml`) when the local read
answers Forbidden — probe once, never retry-loop. The synthetic eval seeds a
short-duration self-signed Certificate in `kube-system` through that vantage,
proves it flagged, and deletes it after.

Deep-dive commands: the deep-dive section below covers investigating a finding,
filing, and the synthetic-reproduction eval.

## TLS Certificate Expiry (deep dive)

- Fleet cluster: nishir, kubeconfig under the agent home
  (`kubeconfig-nishir`) (RBAC read-mostly: HTTPRoute reads yes;
  `certificates.cert-manager.io` list/get and Issuer reads Forbidden
  for the automata identity, measured 2026-12-07 — `kubectl auth can-i`
  answers no, the API answers Forbidden).
- CP-admin vantage: `ssh root@ashira` with
  `KUBECONFIG=/etc/rancher/rke2/rke2.yaml` and
  `/var/lib/rancher/rke2/bin/kubectl`; the in-cluster census read runs there
  when the local credential is Forbidden. Read-mostly: the only CP-admin writes
  this surface makes are the eval's seeded test Certificate, deleted in the same
  run.
- Filing target: shikanime-labs/manifests#3329 while it stays open;
  a closed issue routes each new identity to a fresh issue referencing it. The
  manifests issue tracks this surface's own closure; the sweep files findings
  there, it never closes anything.
- State snapshot:
  `tls-expiry-sweep-state.json` under the state dir (`HERMES_TRIAGE_STATE_DIR`
  or `$HERMES_HOME/triage-state`) holds `filed_identities`, `not_after`, and
  `last_run`; a missing or empty file means first run.
- The trigger (operator decision 2026-12-02, manifests#3329):
  flag when `notAfter - now < max(30 days, 3 x renewBefore)` over the full
  Certificate set. An absolute 30-day window fires forever on healthy short-
  duration certs — vpa-webhook (duration 168h, renewBefore 24h) is permanently
  inside it — so the window scales with `renewBefore` and floors at 30 days for
  ACME certs whose `renewBefore` is unset or small. No listener-graph join:
  internal webhook certs stay watched under the same uniform rule.
- Measured consequence (2026-12-07): the formula still flags
  vpa-webhook in its final days (`notAfter` 2026-12-11, renewal 2026-12-10) —
  that is correct behavior on a live cert, and the finding clears the day it
  renews. `inference-studio-tls` (`notAfter` 2027-01-01, renewal 2026-12-11)
  flags on the plain 30-day bar.
- Two reads, complementary: the in-cluster read cannot see a
  stale chain still being served after renewal, and the edge probe cannot see
  certs no hostname serves. A silently broken HTTP01 solver serves the old leaf
  until expiry with zero signal from cert-manager beyond the expiry date itself
  — the served-vs-CR diff is the decidable read for that class.
- Served-leaf probe: python `ssl` socket to `:443` with SNI, peer
  DER decoded via `ssl._ssl._test_decode_cert` on a temp PEM (measured
  2026-12-07: `getpeercert()` returns `{}` for unverified contexts, the binary-
  form DER decode carries `notAfter`). No `curl`, no shell in `scripts/`.
- Cross-check domain: only CR-backed hostnames — a hostname whose
  `spec.dnsNames` appear on a `Certificate`. The `*.<tailnet-domain>` hosts
  serve tailscale-operator ACME certs no Certificate CR owns (measured baseline:
  served `notAfter` differs from the backing CR by hours), so the diff false-
  positives on every ts.net host; they are out of scope.
- Hostname enumeration: `httproutes.spec.hostnames` deduplicated
  (80 declared, 2026-12-07; 25 `*.<tailnet-domain>` do not resolve from
  automata, 10 time out on the acl-blocked tags in manifests#3149). Unreachable
  is a recorded line, never a finding of this surface.
- The TLS Secret population is not this surface: 112
  `kubernetes.io/tls` Secrets exist cluster-wide including orphaned residue
  (manifests#3329 premise correction). The census watches `Certificate` CRs and
  served leaves; a Secret with no CR and no listener is a separate scope
  decision.
- Synthetic-reproduction eval (vehicle A): run the staged
  fixture eval per `sks-review` `references/toolchain.md`; it
  seeds a solver-less self-signed Certificate
  (`duration: 48h`, `renewBefore: 6h`, ClusterIssuer `nishir-selfsigned`) in
  `kube-system` via the CP-admin vantage, waits for Ready, asserts the sweep
  flags it end to end, deletes it, and proves the finding clears. The seeded
  name is `pz-probe-tls-<ts>`; verify zero leftovers after any manual run.
- Fleet probe hygiene: every seeded eval object is deleted in the
  eval's EXIT trap; verify zero `pz-probe` leftovers (`kubectl get
  certificates.cert-manager.io -A | grep pz-probe` and `kubectl get pods -A |
  grep pz-probe`) after any manual run.
