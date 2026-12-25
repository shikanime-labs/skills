# Kubernetes Manifests Authoring

Author YAML manifests and kustomize overlays in a manifests-class repo
(Flux + Kustomize GitOps) the way the fleet already reads them: one kube
resource per file named after it, sorted lists, each concern owned by the
layer that needs it, and every change proven by rendering before it ships.
The repo's own `AGENTS.md` is the per-repo source of truth for the directory
layout — read it first. This skill carries the authoring discipline and the
corrections that came from real incidents.

For shikanime-org specifics (hostname zones, tailnet label set, monitoring
CRDs) when operating in a shikanime org, see the sections below.

## When to Use

- Adding or editing workloads, Services, Ingresses, PVCs, netpols, probes, VPA
  objects, or Flux `Kustomization`/`HelmRelease` resources in a manifests-class
  repo. - Deciding where a change belongs: base vs overlay, which patch type,
  which layer owns a generator. - Verifying a manifests change against the live
  cluster before opening the PR (read
  `references/kubernetes-manifests.md` for the sizing and
  drift recipes). - Wiring or proving a
  schema-validation check (kubeconform) over rendered manifests, gating an
  admin-state HTTPRoute with an Envoy SecurityPolicy, reasoning about Flux
  GC/prune behavior, or reviving an orphaned PR branch — read
  `references/kubernetes-manifests.md`.

Don't use for: the Nix side of a render flake — that is
`sks-edit`. sops-encrypted `.enc.*` files — that is
`sks-edit`. Worktree, commit, and PR mechanics
— `sks-delegate` / `sks-commit` / `sks-pr`. Deep recipes for Gateway route
audits live in `sks-dev`'s `references/route-audit.md` behind an explicit
load condition.

## Procedure

1. **Read the repo's `AGENTS.md`.** It defines the domain split
   (workloads, platform controllers, shared config, cluster entrypoints),
   the file-naming convention, and per-cluster composition. If it is absent,
   derive the layout from the existing tree instead of inventing one.
   Completion check: you can name the directory your change belongs in and
   the files it touches.

2. **Name and shape files by the repo convention.** One kube kind per file,
   named `<short-kube-resource-name>.yaml` (`sts.yaml`, `svc.yaml`,
   `hr.yaml`, `netpol.yaml`, `pvc.yaml`), every list in a
   `kustomization.yaml` sorted, and no dangling files — every file on disk
   is referenced by a `path:`, `files:`, `envs:`, or inline entry.
   Completion check: `kustomize build` of the target overlay resolves every
   file it lists.

3. **Place the change in the layer that owns the concern.** Base carries
   what every cluster/flavor shares; overlays carry cluster- or
   flavor-specific deltas. Storage classes stay in base — overlays never
   patch the class. Hostnames never duplicate across flavors: each
   flavor's overlay owns its hostname set (one wildcard per ingress class
   or DNS zone). A transform needed by every flavor of a cluster goes in
   the cluster overlay (flavors build on it via `resources:`); a transform
   for one flavor goes in that flavor's overlay. Completion check:
   reverting the base change leaves every other cluster rendering
   unchanged.

4. **Patch with the default type for the target.** Core kube resources
   (StatefulSet, Deployment, Service, Ingress) get a strategic-merge file
   `patch-<resource>.yaml` listed under `patches:`. JSON6902 is for CRDs
   and for what strategic merge cannot express — list appends like
   `env/-`, or keyed lists without merge keys (ingress hostnames append
   with `op: add` on the list path and a scalar `value:`). Kustomize
   rewrites core-resource references to generated Secrets/ConfigMaps
   itself; `namereference.yaml` entries are only for CRDs. Completion
   check: each patch file appears exactly once under `patches:` and the
   render shows the intended result.
   **Never use `$patch: delete`.** If a resource should not exist in some
   scope, do not delete-patch it in that overlay — move the resource
   itself to the correct scope (base only if universal; otherwise into the
   components or overlays that actually need it) so no scope ever has to
   remove it. Delete-patches are also fragile: kustomize hard-fails the
   whole render when the target is absent (a stale VPA delete entry broke
   a victoria-metrics overlay exactly this way).

5. **Generate config and secrets in the overlay that consumes them.**
   Generators in a parent overlay are invisible to a child overlay — the
   rendered names carry a hash suffix a child cannot guess. Secret sources
   are sops-encrypted files (field-level encryption, decrypted by the
   GitOps controller at reconcile time) feeding `secretGenerator`, with
   the source file in a subfolder named after the secret. Never commit
   decrypted output. Completion check: the reference in the workload and
   the generator entry sit in the same overlay the Flux `Kustomization`
   reconciles.

6. **Size from live usage, never from estimates.** PVC/PV sizes grow to the
   next power of two above measured live usage — verify with `df`/`du`
   in-cluster before writing the number. No speculative multiples.
   Completion check: the PR names the measurement the new size came from.

7. **Ship monitoring and probes with the workload.** Probes target the
   pod's own port (`tcpSocket.port` on a named container port), never a
   secondary-CNI address. Every app exposing a signal ships its scrape
   config and alert rules in the same change, using the repo's monitoring
   CRDs (ServiceMonitor/PrometheusRule or their VictoriaMetrics
   equivalents), each rule keyed on a signal the app actually reports,
   each alert carrying `labels.severity` and `annotations.summary`.
   Monitoring is part of the app, not a follow-up. Completion check: the
   alert rule queries a series the app's scrape emits.
   Scrape placement: in-cluster wins unless impossible. Keep a host-level
   vmagent scrape only when in-cluster scraping cannot reach the endpoint
   — loopback-only targets or endpoints needing host certs (etcd,
   kube-proxy, node-local DNS). Anything a cluster Service or Pod can
   reach is scraped in-cluster (VMServiceScrape/VMPodScrape); a host
   scrape duplicating in-cluster coverage is deleted from the module, not
   gated behind an opt-out flag. Before choosing a scrape's home, count
   the nodes/pods each side actually covers: a host scrape gated to a
   node role cannot replace an in-cluster scrape of a DaemonSet running
   on every node, and vice versa.

8. **Render, then ship.** `kustomize build` every directory you touched;
   for a wide change, sweep every directory holding a
   `kustomization.yaml`. Specialized overlays apply the repo's standard
   label set with `includeTemplates: true`, and image `version` stays
   synced to the base image tag — bump it in the same PR as any `newTag`
   change. Then commit per `sks-commit`. Completion check: renders succeed
   and `git diff --stat origin/main..HEAD` shows only the intended files.

## Pitfalls

- **Kustomize replaces, not merges, VCT list entries.** An overlay patch to
  `volumeClaimTemplates` must restate every field of the entry; a
  partial patch silently drops the rest. Changing `storageClassName` in an
  existing STS also does nothing to live PVCs — the flip recipe is in
  `references/kubernetes-manifests.md`.
- **Generator not in the active overlay → `MountVolume.SetUp failed ...
  configmap not found`.** Diagnose which path Flux reconciles
  (`ks.yaml` → `path:`), find the reference in the render, and generate in
  that overlay — or rewrite the reference via patch.
- **Two `patches:` map keys in one kustomization is a YAML duplicate-key
  error.** One `patches:` list; routing and netpol patches are separate
  entries in it.
- **Kustomize v5 JSON6902 traps.** A patch file is a single ops-list doc
  (a multidoc `{patch,target}` file fails to parse); `add` on an existing
  member acts as replace (RFC 6902); a component referencing a named probe
  port must declare that `containerPort` in the same patch tree. A scalar
  `value:` appends one hostname — a list value appends a nested list.
- **Probes against a secondary-CNI address restart-loop healthy pods.**
  Kubelet dials probes from the node network namespace, so a macvlan/br1
  address times out forever and liveness kills a working pod.
- **A suspended `Kustomization` freezes its last-applied revision** —
  dependents block until it unsuspends. Suspend only as deliberate interim
  relief, never as a landing state.
- **The fix is the commit.** Flux reverts a live `kubectl patch` at the
  next reconcile. A running object with no manifest in the repo is drift —
  delete it, never build on it.
- **Do not hand-edit generated YAML** (e.g. sorting a rendered
  kustomization): fix the generator (Nix, Helm, or script) and re-render
  (`sks-edit` for the Nix case).
- **Never run a bare whole-tree `nix fmt` in a mixed repo.** It rewrites
  every treefmt-owned file and can corrupt `.enc.*`; scope it to the Nix
  trees you touched. Where a cold `nix fmt` builds the whole formatter
  closure (minutes), run it as a tracked background job and judge
  `git status` ONLY after its completion notification — the formatter can
  rewrite hundreds of files AFTER an early status check reported the tree
  clean. Before packaging fmt drift, revert any `.enc.*` file the
  formatter touched (a reformat around the sops envelope still decrypts,
  so envelope damage is silent) and verify their absence from the diff;
  drift clearance ships as its own formatting-only PR, never folded into
  a content PR.
- **Before moving a port, enumerate every consumer in BOTH repos and probe the
  live front before promising to change it.** Grep the manifests tree for the
  port number AND the named `targetPort`: the number hides in the Service
  port, every HTTPRoute `backendRefs`, the KubeVirt `interfaces[].ports`
  masquerade list, and any JSON6902 `backendRef` patch in a flavor overlay —
  plus the firewall opening in the machines profile and the app README. A
  tailnet front is usually a Gateway with `loadBalancerClass: tailscale`, not a
  `tailscale serve` on the box: run `tailscale serve status` on the host before
  telling anyone what has to be updated. Route and workload must move in the
  same apply, or the origin points at a dead port between them — so the port
  change belongs in the same PR as the image bump.
- **`kubectl port-forward` bypasses netpols.** Proving connectivity through
  a port-forward proves nothing about the policy path.
- **A configMapGenerator hash covers DATA only** — annotations/labels
  leave the suffix unchanged; flip a hash with a `literals:` entry and
  verify by rendering (`references/kubernetes-manifests.md`).
- **Flux GC prunes only inventory-listed objects** — a kubectl-created
  object with flux labels is never garbage-collected; check `spec.prune`
  - inventory before writing new prune plumbing
  (`references/kubernetes-manifests.md`).
- **One secretGenerator per sops envelope** — several `.enc.env` files in
  one generator collide on the `sops_*` metadata keys and the render
  fails; split per envelope and assemble at runtime.
- **Never hardcode a runtime cluster IP (ClusterIP / service IP) into
  host or repo config to make a target reachable.** Fix the root cause —
  wrong service name, missing host resolver route — in the framework
  module that owns the dependency. A loopback scrape of a hostNetwork
  endpoint beats both DNS surgery and an IP literal; when the fix rests
  on a design decision the operator wants to weigh, split it into its own
  draft PR carrying the open questions instead of bundling it with the
  settled correction.
- **A failed `git checkout -b` leaves you on the current branch** — verify
  `git branch --show-current` before the next commit or the mutation
  lands on local main; reset with `git reset --hard origin/main`.
  Identity/signing failures on fleet repos surface at PUSH time as
  GH007/email-privacy rejections — recover with
  `git commit --amend --reset-author`.

## Verification

```bash
# every touched overlay renders
kustomize build apps/<app>/overlays/<cluster> > /dev/null && echo render-ok

# no dangling files: each path/ files/ entry resolves
kustomize cfg cat apps/<app>/overlays/<cluster> > /dev/null 2>&1 || true

# diff is exactly the intended files (isolation worktree, per sks-delegate)
git diff --stat origin/main..HEAD
```

Done when renders succeed, the diff is scoped, and — for changes that
interact with live state — the live cross-check passed
(`references/kubernetes-manifests.md`).

## See also

- `sks-edit` — the Nix side of a render flake; the generated-YAML
  surface is this skill.
- `sks-edit` — decrypt-editing the `.enc.*` sources.
- `sks-dev` — branch/push/land loop; carries the route-audit,
  image-pinning, and migration references.
- `sks-commit` / `sks-pr` — commit shape and PR envelope.
- `sks-review` — reviewer lens before merge.

## Shikanime Org Conventions

Read this when authoring manifests in a shikanime-org repo. The skill body
is generic; these are the org instantiations.

## Hostname zones

- `overlays/<cluster>/` owns `*.i.shikanime.studio`.
- `overlays/<cluster>-tailnet/` owns `*.<tailnet-domain>`.
- Hostnames never duplicate across flavors; the tailnet overlay is the
  flavor overlay for tailnet-only exposure.

## Label set

Tailnet overlays carry the five-key `app.kubernetes.io` label set with
`includeTemplates: true`.

## Monitoring CRDs

The fleet uses VictoriaMetrics CRDs: `vmservicescrape.yaml` for scrape
config and `vmrule.yaml` for alert rules, under `components/monitoring/`.

## Sizing

PVC sizes are taken from measured live-cluster usage before the PR
(`live-cross-check.md`); the user sizes from the live cluster.

## Live-Cluster Cross-Check

Read this when a manifests change interacts with live cluster state: sizing
a volume from measured usage, changing a storage class, or reconciling a
running object against the repo before opening the PR. The user sizes from
the live cluster before PRs; these are the recipes that made that safe.

## Size from live, then write the manifest

Before sizing or expanding a PVC:

```bash
kubectl --context <cluster> -n <ns> exec <pod> -- df -h /<mount>
kubectl --context <cluster> -n <ns> exec <pod> -- du -sh /<mount>/*
```

New size = next power of two above the measured usage (1Gi, 2Gi, 4Gi, 8Gi,
...). Not a round "looks safe" multiple, not headroom guessed from vibes.
The PR names the measurement.

## Changing a storage class is not a patch

`storageClassName` is immutable on a PVC. Editing it in an STS base changes
only future volumes; existing PVCs keep the old class forever. The flip
recipe (verified):

1. Put the new class in the STS template first (base or owning overlay).
2. Scale down / delete the pod.
3. Delete the PVC (and PV for static/retained volumes) of the affected
   workload — data loss surface: confirm the workload's data is disposable
   or backed up before this step.
4. Let the controller recreate pod + PVC on the new class.

For a VCT → hostPath migration: `kubectl delete sts <name>
--cascade=orphan` so pods survive, then recreate the STS. hostPath
directories created root:root 0755 deny writes to non-root containers
(EPERM at uid 65532) — chown via a one-shot alpine container running
`runAsUser: 0`.

## Drift policy

A running object with no manifest in the repo is drift. The repo is the
source of truth: delete the live object or adopt it as a manifest — never
build changes on top of an un-manifested object. A live `kubectl patch` is
temporary by construction: Flux reverts it at the next reconcile. Suspending
the Flux `Kustomization` (`spec.suspend: true`) is interim relief only —
it also freezes the last-applied revision, so dependent Kustomizations
block until it unsuspends.

## Verify what Flux actually reconciles

The active overlay is what the cluster's `Kustomization` names, not the
directory you happen to be editing:

```bash
kubectl --context <cluster> -n flux-system get kustomization <name> \
  -o jsonpath='{.spec.path}'
```

A reference that renders in `apps/<app>/base` but not in the reconciled
overlay path does not exist as far as the cluster is concerned — this is
the generator-not-found failure mode in the SKILL.md pitfalls.

## Fleet Manifest Patterns

Proven mechanics for fleet manifests-class repos: schema validation, Flux
GC behavior, admin-auth gates, and reviving orphaned PR branches.

## kubeconform over CRD-heavy renders

Default schemas alone fail with "could not find schema" on CRDs. Validate
with the datree catalog:

```bash
kubeconform -strict -ignore-missing-schemas \
  -schema-location default \
  -schema-location 'https://raw.githubusercontent.com/datreeio/CRDs-catalog/main/{{.Group}}/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json'
```

Cataloged kinds validate strictly; org-internal CRDs pass through.
Negative-control accordingly: an unknown `apiVersion` falls into
ignore-missing and stays green; mutate a FIELD (`replicas` → `replicasX`)
to prove the check can actually fail. Smoke-set renders (app base, app
overlay, infra base, cluster entrypoint) complete in seconds locally —
run them before any CI wiring.

## Flux GC and generator mechanics (proven on fleet manifests)

- **A configMapGenerator hash covers DATA only.** `options.annotations`
  and `options.labels` leave the suffix unchanged — to flip the hash for
  a prune/live-proof, add a `literals:` entry (an inert key nothing reads
  is fine). Verify by rendering: same suffix = the change did nothing.
- **Flux GC prunes only objects listed in the Kustomization's
  inventory.** A kubectl-created object carrying the flux labels is not
  in inventory and is never garbage-collected — that is the whole
  orphan-generation class. Before writing a "prune step" for recurring
  stale generations, verify the mechanism already exists: `spec.prune:
  true` on the KS plus `grep <name>` over the KS object. If the live
  generation is inventory-listed, a source change alone produces
  new-hash → GC drops the old one on the same reconcile; no new plumbing
  and no PR for it.
- **One secretGenerator per sops envelope.** Several `.enc.env` files in
  a single generator collide on the `sops_*` metadata keys and the render
  fails — split them per envelope and assemble at runtime (projected
  volume, entrypoint concatenation).

## Envoy SecurityPolicy gates (fleet pattern)

Gate every admin-state `*.i.shikanime.studio` HTTPRoute with an Envoy
`SecurityPolicy` (OIDC, issuer `https://accounts.i.shikanime.studio`).
A gate is several moving parts and all land in ONE PR: the
SecurityPolicy, the `<app>-oidc-client` `secretGenerator` in the overlay
kustomization, and the authelia client registration inside the authelia
configuration envelope. Forgetting the generator still renders cleanly but
deploys a SecurityPolicy whose Secret never exists.

Full recipe — SecurityPolicy shape, authelia client entry, envelope
registration, render verification:
`sks-edit` references/sops-secrets.md`.

## Reviving an orphaned PR branch

Probe `git merge-base origin/main <pr-head>` BEFORE attempting a rebase.
An empty result means the branch shares no history with main: rebase is
structurally impossible and will replay unrelated history from the repo's
first commit. Rebuild instead — fresh branch off `origin/main`,
`git checkout <pr-ref> -- <paths>` per file tree, re-apply the PR's
deletions explicitly, reconcile overlap files, then force-push the SAME
branch name so the PR updates in place.

A rebuilt branch carries none of the original commit's guarantees:
re-audit embedded secrets, config freshness, RBAC wiring and image
references from the live system before pushing.
