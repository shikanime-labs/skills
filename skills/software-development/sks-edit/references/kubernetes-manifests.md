# Kubernetes Manifests Authoring

Author manifests and kustomize overlays in a manifests-class repo (Flux and
Kustomize) the way the fleet already reads them. The repo's own `AGENTS.md` is
the source of truth for its directory layout: read it first. The Nix side of a
render flake is `references/nix.md`; `.enc.*` files are
`references/sops-secrets.md`; worktree, commit and PR mechanics are
`sks-dev`, `sks-commit` and `sks-pr`.

## Contents

- Procedure
- Base, components, overlays
- App conventions
- Changes that touch running state
- Size from live, then write the manifest
- Changing a storage class is not a patch
- Pitfalls
- kubeconform over CRD-heavy renders
- Envoy SecurityPolicy gates
- Org instantiations
- Reviving an orphaned PR branch
- Verification

## Procedure

1. **Read the repo's `AGENTS.md`.** Done when you can name the directory your
   change belongs in and the files it touches.

2. **Name and shape files by the repo convention.** One file per kind, named
   `<short-kube-resource-name>.yaml` (`sts.yaml`, `svc.yaml`, `netpol.yaml`);
   several resources of a kind are YAML documents in that file. Sort every
   list in a `kustomization.yaml` and every Flux `dependsOn`. Every file on
   disk is referenced by an entry.

3. **Place the change in the layer that owns the concern** (next section).
   Done when reverting it leaves every other cluster rendering unchanged.

4. **Patch with the default type for the target.** Core resources get a
   strategic-merge file `patch-<resource>.yaml` under the one `patches:` list.
   JSON6902 is for CRDs and for what strategic merge cannot express: list
   appends such as `env/-`, or lists without merge keys.
   **Never use `$patch: delete`.** Move the resource to the scope that needs
   it. A delete patch also fails the whole render once its target is gone.

5. **Generate config and secrets in the overlay that consumes them.** A
   generator in a parent overlay is invisible to a child overlay, because the
   rendered name carries a hash suffix. Keep that suffix: it is what rolls the
   pods on a change. Kustomize rewrites the reference in core resources; teach
   a custom resource with a `nameReference` entry in `namereference.yaml`,
   never with `disableNameSuffixHash`. Never commit decrypted output.

6. **Size from live usage and past incidents, never from estimates.** The PR
   names the measurement.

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

8. **Render, compare, ship.** `kustomize build` every directory you touched,
   and every directory with a `kustomization.yaml` for a wide change. For a
   refactor, diff the render before and after with list order kept: an env or
   volume entry that moved restarts the pod. Keep the label settings of the
   sibling apps, `includeTemplates` above all: turning it on or off changes the
   pod template and restarts the app. The image `version` label moves with
   `newTag`.

## Base, components, overlays

| Layer | Holds | Test |
| --- | --- | --- |
| `base/` | what every deployment of the app shares | names no database, sign-on or other app |
| `components/<feature>/` | anything the app can run without, or that depends on something else (`postgres`, `oidc`, `tls`, `gpu`, `monitoring`) | removing it removes all of the feature: env, ports, mounts, routes, policies |
| `overlays/<cluster>/` | the environment: secrets, hostnames, issuers, affinity | another cluster would write another value |

- Storage classes stay in base; overlays never patch the class.
- Hostnames never duplicate across flavors: each flavor's overlay owns its
  hostname set. A transform every flavor needs goes in the cluster overlay,
  which flavors build on through `resources:`.
- Components apply in listed order, before the overlay's own patches. A
  strategic merge puts new list items first. `envFrom` and projected `sources`
  are replaced whole.
- Before you move or rename a resource, check what Flux will prune. A database,
  a claim or a namespace that leaves the inventory is deleted with its data.

## App conventions

- **Depend on what you use.** An app's Flux `dependsOn` names the apps it calls,
  not their databases, plus its own database.
- **In-cluster callers use `<service>.<namespace>.svc.cluster.local`**, not the
  public hostname. Check the client first: some treat a `.local` host as a
  local server and change their behavior.
- **Refer to ports by name** wherever the resource allows it.
- **Encrypt in-cluster traffic when the app supports TLS itself**: issue a
  certificate and mount it. Do not add a proxy only for that.
- **Pod hardening lives in the Gatekeeper mutations**, on by default with an
  escape hatch: an app states a security value only to differ, and is then
  listed in the matching check. Replica counts stay explicit, because the
  database CRDs fill theirs in before a mutation runs.
- **A Deployment unless it needs a StatefulSet**, meaning a claim per replica or
  a stable identity. With one writer, use strategy `Recreate`.
- **Caches**: one that refills quickly is an `emptyDir` with a `sizeLimit` and
  some margin, since going over evicts the pod. Only a cache that takes long to
  refill gets a `local-path` volume.
- **Resource claims carry the kind as a suffix**: `<app>-gpu`.
- **Leave out what does nothing**: a VPA in mode `Off`, a topology spread or
  affinity nobody needs, a prune or force annotation where one manual delete
  does it, a value that repeats a chart's default.
- **Dashboards** share one layout, and overlapping ones merge. Start from the
  project's official dashboard if it has one.

## Changes that touch running state

The repo is the source of truth. A running object with no manifest is drift:
adopt it or delete it, never build on it. **The fix is the commit**, because
Flux reverts a live change at its next reconcile.

- **Temporary relief** goes in with `kubectl apply` after
  `flux suspend kustomization <name>`, and is reported. Suspending by
  `kubectl patch` does not hold: the parent Kustomization writes the field
  back. A suspended Kustomization freezes its revision and blocks its
  dependents, so it is never a landing state.
- **Changing a workload's kind** starts the new object before Flux prunes the
  old one, and both run on one database or volume. Suspend, merge, scale the
  old one to 0, wait for its pod to go, resume.
- **Before a restart or a move**, check that a node can take the pod (memory
  requests, volume placement, cordons), that the data has a second healthy
  copy, and take a snapshot when it cannot be rebuilt.
- **Read which path Flux reconciles** before trusting a render:
  `kubectl -n flux-system get kustomization <name> -o jsonpath='{.spec.path}'`.
- **Another thread or person may be working on the cluster.** One owner per
  volume, node and database at a time (`sks-task` `references/fan-out.md`).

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

## Pitfalls

- **Kustomize replaces, not merges, VCT list entries.** An overlay patch to
  `volumeClaimTemplates` must restate every field of the entry; a
  partial patch silently drops the rest.
- **`MountVolume.SetUp failed ... configmap not found`.** The generator is not
  in the overlay that Flux reconciles (`ks.yaml` → `path:`). Generate it there,
  or rewrite the reference with a patch.
- **Kustomize v5 JSON6902 traps.** A patch file is a single ops-list doc
  (a multidoc `{patch,target}` file fails to parse); `add` on an existing
  member acts as replace (RFC 6902); a component referencing a named probe
  port must declare that `containerPort` in the same patch tree. A scalar
  `value:` appends one hostname — a list value appends a nested list.
- **Probes against a secondary-CNI address restart-loop healthy pods.**
  Kubelet dials probes from the node network namespace, so a macvlan/br1
  address times out forever and liveness kills a working pod.
- **Do not hand-edit generated YAML**, not even to sort it: fix the generator
  (Nix, Helm, or script) and re-render (`references/nix.md`).
- **A whole-tree `nix fmt` rewrites every file treefmt owns**, sometimes after
  an early `git status` read clean. Scope it, or wait for its end. It may
  reformat the metadata of `.enc.*` envelopes: decrypt-check those. Format
  drift ships as its own PR.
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
- **A configMapGenerator hash covers DATA only.** Annotations and labels leave
  the suffix unchanged; add a `literals:` entry to flip it, and verify by
  rendering.
- **Flux GC prunes only inventory-listed objects.** An object made by `kubectl`
  is never collected, even with Flux labels. Read `spec.prune` and the
  inventory before you write any prune plumbing.
- **One secretGenerator per sops envelope.** Several `.enc.env` files in one
  generator collide on the `sops_*` keys and the render fails; split per
  envelope and assemble at runtime.
- **Never hardcode a runtime cluster IP** to make a target reachable. Fix the
  wrong service name or the missing resolver route in the module that owns it.
  When that rests on a design decision, give it its own draft PR.

## kubeconform over CRD-heavy renders

Default schemas alone fail with "could not find schema" on CRDs. Validate
with the datree catalog:

```bash
kubeconform -strict -ignore-missing-schemas \
  -schema-location default \
  -schema-location 'https://raw.githubusercontent.com/datreeio/CRDs-catalog/main/{{.Group}}/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json'
```

Cataloged kinds validate strictly; org-internal CRDs pass through.
kubeconform lowercases the kind before it fills `{{.ResourceKind}}`, so look a
schema up in lowercase: a 404 on the capitalized URL does not mean the CRD was
skipped.
Negative-control accordingly: an unknown `apiVersion` falls into
ignore-missing and stays green; mutate a FIELD (`replicas` → `replicasX`)
to prove the check can actually fail. Smoke-set renders (app base, app
overlay, infra base, cluster entrypoint) complete in seconds locally —
run them before any CI wiring.

## Envoy SecurityPolicy gates

Gate every admin-state `*.i.shikanime.studio` HTTPRoute with an Envoy
`SecurityPolicy` (OIDC, issuer `https://accounts.i.shikanime.studio`).
A gate is several moving parts and all land in ONE PR: the
SecurityPolicy, the `<app>-oidc-client` `secretGenerator` in the overlay
kustomization, and the authelia client registration inside the authelia
configuration envelope. Forgetting the generator still renders cleanly but
deploys a SecurityPolicy whose Secret never exists.

Full recipe — SecurityPolicy shape, authelia client entry, envelope
registration, render verification:
`references/sops-secrets.md`.

## Org instantiations

- `overlays/<cluster>/` owns `*.i.shikanime.studio`;
  `overlays/<cluster>-tailnet/` owns `*.<tailnet-domain>` and carries the
  five-key `app.kubernetes.io` label set.
- Monitoring uses the VictoriaMetrics CRDs under `components/monitoring/`:
  `vmservicescrape.yaml` and `vmrule.yaml`.
- Cloud resources outside the clusters, such as buckets and DNS, live in one
  `alchemy.run.ts` at the repo root, not in Terraform.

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

## Verification

```bash
kustomize build apps/<app>/overlays/<cluster> > /dev/null && echo render-ok
git diff --stat origin/main..HEAD
```

Done when renders succeed, the diff is scoped, and a change to live state was
read back from the cluster after Flux applied it.
