# KubeVirt/CDI

Virtualization-layer audit surface for the nishir fleet (KubeVirt
VMs on RKE2 hosts, CDI for disk/image imports). The six generic
surfaces never read these objects directly, so VMI lifecycle,
virt-handler health, CDI readiness and Longhorn↔KubeVirt storage
coupling surface only indirectly — via generic kube-state-metrics
alerts or not at all.

## Vantage

- Fleet kubeconfig under the agent home (`kubeconfig-nishir`;
  automata read+debug): pod reads in `cdi` and DaemonSet reads in
  `kubevirt-system` answer yes; VMI, CDI CR and DataVolume reads
  are Forbidden (measured 2026-12-07, `kubectl auth can-i`). The
  surface section therefore runs from the CP-admin vantage:
  `ssh root@ashira` with
  `KUBECONFIG=/etc/rancher/rke2/rke2.yaml` and
  `/var/lib/rancher/rke2/bin/kubectl`. Probe the local credential
  once per sweep; on Forbidden switch vantage, never retry-loop.
- Read-only posture: this surface files findings, it mutates
  nothing. Filing repo: shikanime-labs/manifests.

## Reads

Run each read and record one line per flagged object:

- `kubectl get vmis.kubevirt.io -A -o json` — every VMI whose
  `Ready` condition is not `True`, with `status.phase`,
  `status.migratable`, `status.nodeName` and any
  `status.migrationState` (target node, phase, failure reason).
  A VMI stuck in `Pending`/`Scheduling` with no Ready condition
  is the same class: record the line.
- `kubectl get ds virt-handler -n kubevirt-system -o json` —
  `.status.desiredNumberScheduled` vs `.status.numberReady` (and
  `numberUnavailable`): the per-node handler health cross-check.
  A shortfall pinned to one node is a node-shaped signal (see
  ownership below), a fleet-wide shortfall is this surface's.
- `kubectl get cdi cdi -o json` (cluster-scoped singleton) —
  `.status.conditions`: `Available`, `Progressing`, `Degraded`.
  `Degraded=True`, `Available=False` or `Progressing=True` stuck
  beyond a rollout window each file a finding.
- `kubectl get pods -n cdi -o wide` plus
  `kubectl get pods -n kubevirt-system -o wide` — pod phase and
  node per pod. Terminating wedges are recorded (see AC3 below),
  never filed from this surface when node-caused.
- `kubectl get datavolume -A -o json` — stuck imports: a
  DataVolume whose `status.phase` is `ImportScheduled`/`ImportInProgress`
  (or `status.conditions[Ready]` not True) past its expected
  window, with the import pod named when present.

## Completion check

Every VMI not Ready and every CDI condition False (or Degraded
True) has a recorded line; the virt-handler DaemonSet desired vs
ready numbers are recorded alongside, so a quiet read is
cross-checked against handler readiness — `sweep: N VMIs
enumerated, M not Ready; virt-handler desired D ready R; CDI
Available=X Progressing=Y Degraded=Z; K DataVolumes`. A sweep
that cannot read a class declares it unreadable from the vantage
used; silence is never a clean surface.

## Finding ownership (operator decision 2026-12-02, option A)

This surface files only virtualization-layer findings: CDI or
KubeVirt CR `Degraded=True` / `Available=False`, VMIs not Ready,
stuck DataVolume imports, and fleet-wide virt-handler shortfall.
Pod-level wedges attributable to a NotReady node — Terminating
pods pinned to a node that cannot finalize them — are recorded
as a cross-reference line to the node issue (manifests#3261
class), never filed separately. During a node outage the surface
stays quiet on node-caused wedges: the `kubectl get cdi cdi`
conditions read self-heals while the zombie pods linger, and a
surface that filed them would fire on the node's outage, not on
CDI health. Dedup on namespace/name against
shikanime-labs/manifests.

## AC3: the cdi-operator wedge class

The wedge class as originally written (Terminating pod pinned to
a NotReady node while the CR reports Degraded) is recorded
out-of-scope-with-rationale under the option-A boundary above,
and the residue is still caught by a read: the
`kubectl get pods -n cdi` Terminating-wedge line is recorded on
every sweep with its node, age and deletion timestamp, and
cross-referenced to the node issue. Live history (manifests#3326
refine, 2026-11-08): two `cdi-operator` zombies sat Terminating
on NotReady fushi (~5h, no finalizers — the dead kubelet can
never finalize them) while the CR already reported
`Available=True Degraded=False`; the conditions read alone would
have missed the residue, the pod read alone would have filed
the node's outage as a CDI finding. Both reads, option-A
ownership: record the wedge line, file only if the CR conditions
also degrade.

## Baseline (first live run, 2026-12-07)

Executed from the CP-admin vantage; output attached to
manifests#3326. Nodes all Ready (fushi recovered). One VMI
(`shikanime/automata-0`, phase Running, Ready=True, node
sashina). virt-handler desired 8 ready 8. CDI conditions
Available=True Progressing=False Degraded=False. CDI pods all
Running on ashira/nemishi — no Terminating wedges, the
2026-11-08 zombies gone. Zero DataVolumes. No virtualization-
layer findings; the completion check lines above are the audit
receipt.
